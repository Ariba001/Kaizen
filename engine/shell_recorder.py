"""THE SHELL RECORDER: runs Linux commands and takes a snapshot before each one.

It is recorder.py's twin. A Python snapshot holds the variables. A shell
snapshot holds the folders, the files, and the folder you are standing in.

sandbox.py starts it inside the locked box, where /home/you is a pretend home
folder. The commands are real, so it refuses to run anywhere else.

  {"code": "...", "files": {"notes.txt": "hello", "photos/": null}}
"""
import fcntl
import json
import os
import pty
import re
import resource
import select
import stat
import struct
import subprocess
import sys
import termios
import time

HOME = "/home/you"
SECONDS = 3          # less than the box's own limit, so we can still answer
MAX_STEPS = 100
MAX_FILES = 40
MAX_TEXT = 400       # characters of one file that we show
MAX_OUTPUT = 5000
MARK = "\x1e<done>\x1e"   # invisible characters around it, so it can't be mixed up

# Bash runs this. It reads one command at a time from pipe 3 and runs it, then
# reports on pipe 4 whether it worked and which folder it ended in.
LOOP = r"""
while IFS= read -r -d '' -u 3 command; do
    eval "$command" 3<&- 4>&-
    printf '\036<done>\036%s\037%s\036<done>\036' "$?" "$PWD" >&4
done
"""


def build_home(files):
    os.umask(0o022)
    os.makedirs(HOME)
    os.makedirs("/etc", exist_ok=True)
    with open("/etc/passwd", "w") as f:       # gives you a name in 'ls -l'
        f.write(f"you:x:{os.getuid()}:{os.getgid()}::{HOME}:/bin/bash\n")
    with open("/etc/group", "w") as f:
        f.write(f"you:x:{os.getgid()}:\n")
    for path, text in files.items():
        full = os.path.join(HOME, path)
        if path.endswith("/"):
            os.makedirs(full, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)


def look_at_files():
    """Every file and folder in the pretend home, in order."""
    found = []

    def visit(folder, name):
        for entry in sorted(os.listdir(folder)):
            if len(found) == MAX_FILES:
                return
            full, path = os.path.join(folder, entry), name + entry
            info = os.lstat(full)
            is_folder = stat.S_ISDIR(info.st_mode)
            # 'id' stays the same when a file is moved, so we can draw it moving.
            item = {"path": path, "id": info.st_ino,
                    "kind": "folder" if is_folder else "file",
                    "mode": stat.filemode(info.st_mode)[1:]}
            found.append(item)
            try:
                if is_folder:
                    visit(full, path + "/")
                elif stat.S_ISREG(info.st_mode):
                    item["size"] = info.st_size
                    item["text"] = None       # stays None if we may not read it
                    with open(full, errors="replace") as f:
                        item["text"] = f.read(MAX_TEXT)
            except PermissionError:
                pass

    if os.path.isdir(HOME):       # 'rm -r ~' really deletes it
        visit(HOME, "")
    return found


def tidy(folder):
    """/home/you/photos is written as ~/photos, like in a real terminal."""
    if folder == HOME or folder.startswith(HOME + "/"):
        return "~" + folder[len(HOME):]
    return folder


def understood(code):
    """Ask bash to read the code without running it. Returns its complaint."""
    done = subprocess.run(["bash", "-n"], input=code, capture_output=True, text=True)
    return done.stderr.strip()


def split(code):
    """[(line number, command)]. A loop over many lines stays in one piece."""
    commands, start, piece = [], 1, []
    for number, line in enumerate(code.split("\n"), 1):
        if not piece:
            start = number
            if not line.strip() or line.strip().startswith("#"):
                continue
        piece.append(line)
        text = "\n".join(piece)
        if not line.endswith("\\") and not understood(text):
            commands.append((start, text))
            piece = []
    if piece:
        commands.append((start, "\n".join(piece)))
    return commands


class Bash:
    """One bash that stays open, so 'cd' is remembered by the next command."""

    def __init__(self):
        # A pretend screen (a "pty"). ls makes columns only if it sees a screen.
        self.screen, screen_end = pty.openpty()
        settings = termios.tcgetattr(screen_end)
        settings[1] &= ~termios.OPOST              # leave line endings alone
        termios.tcsetattr(screen_end, termios.TCSANOW, settings)
        fcntl.ioctl(screen_end, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 60, 0, 0))
        commands_out, self.commands = os.pipe()

        def before_start():
            os.dup2(commands_out, 3)
            os.dup2(1, 4)
            # Stops a program that endlessly starts copies of itself.
            resource.setrlimit(resource.RLIMIT_NPROC, (200, 200))

        self.process = subprocess.Popen(
            ["bash", "--norc", "--noprofile", "-c", LOOP, "bash"], cwd=HOME,
            stdin=subprocess.DEVNULL, stdout=screen_end, stderr=screen_end,
            close_fds=False, preexec_fn=before_start,
            env={"HOME": HOME, "PATH": "/usr/bin", "USER": "you", "TERM": "dumb",
                 "LC_ALL": "C.UTF-8", "TABSIZE": "0", "PAGER": "cat",
                 "RAYON_NUM_THREADS": "2"})       # keeps newer versions of sort small
        os.close(screen_end)
        os.close(commands_out)

    def run(self, command, deadline):
        """Returns (what it printed, worked?, folder). Folder is None if bash
        ended, and worked is None if we ran out of time."""
        os.write(self.commands, command.encode() + b"\0")
        seen = b""
        while seen.count(MARK.encode()) < 2:
            ready, _, _ = select.select([self.screen], [], [], max(0, deadline - time.time()))
            if not ready or len(seen) > 10 ** 6:
                return clean(seen), None, None
            try:
                seen += os.read(self.screen, 65536)
            except OSError:                        # the command was 'exit'
                return clean(seen), True, None
        printed, report, _ = seen.split(MARK.encode(), 2)
        code, folder = report.decode(errors="replace").split("\x1f", 1)
        return clean(printed), code == "0", folder


def clean(printed):
    text = printed.decode(errors="replace")
    return re.sub(r"^bash: line \d+: ", "bash: ", text, flags=re.M)


def record(code, files):
    build_home(files)
    steps, folder, output, screen = [], HOME, "", ""
    error, stopped = None, False

    def snapshot(event, line):
        steps.append({"event": event, "line": line, "folder": tidy(folder),
                      "files": look_at_files(), "output": output[-MAX_OUTPUT:],
                      "screen": screen[-MAX_OUTPUT:]})

    problem = understood(code)
    if problem:
        found = re.search(r"line (\d+): (.*)", problem)
        return {"steps": [], "stopped": False, "output": "", "error": {
            "type": "ShellSyntax",
            "line": min(int(found[1]), code.count("\n") + 1) if found else None,
            "message": found[2] if found else problem}}

    commands = split(code)
    if not commands:
        return {"steps": [], "error": None, "stopped": False, "output": ""}
    bash, deadline = Bash(), time.time() + SECONDS
    for line, command in commands:
        if len(steps) == MAX_STEPS:
            stopped = True
            break
        snapshot("line", line)
        printed, worked, new_folder = bash.run(command, deadline)
        steps[-1].update(command=command, printed=printed[:MAX_OUTPUT], failed=not worked)
        output += printed
        screen += f"{tidy(folder)} $ {command}\n{printed}"
        if printed and not printed.endswith("\n"):
            screen += "\n"
        folder = new_folder or folder
        if worked is None:
            stopped = True
            error = {"type": "ShellTimeUp", "line": line,
                     "message": "This command didn't finish"}
        if new_folder is None:
            break
    snapshot("return", line)
    bash.process.kill()
    return {"steps": steps, "error": error, "stopped": stopped,
            "output": output[-MAX_OUTPUT:]}


if __name__ == "__main__":
    # The locked box starts with an empty /home. On a real computer it isn't.
    if os.listdir("/home"):
        sys.exit("This only runs inside the locked box.")
    job = json.loads(sys.stdin.read())
    print(json.dumps(record(job["code"], job["files"])))
