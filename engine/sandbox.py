"""THE SANDBOX: runs the recorder in a locked box, away from your files.

If 'bwrap' works on this computer, the code gets no network and cannot see your
home folder. Without it we still limit time and memory, but the Linux levels
are switched off: a real 'rm' must never run next to your real files.
"""
import functools
import glob
import json
import os
import resource
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SECONDS = 5
# The real Python, even if you started the game with the copy inside libs/.
PYTHON = os.path.realpath(sys.executable)
# The libraries that setup_libs.sh installed, or None.
LIBS = next(iter(glob.glob(os.path.join(os.path.dirname(HERE), "libs", "lib", "python3*", "site-packages"))), None)


def limits():
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (1024 ** 3, 1024 ** 3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (10 ** 6, 10 ** 6))


@functools.cache
def box():
    """The command that builds the locked box, or [] if we can't have one."""
    if not shutil.which("bwrap") or not PYTHON.startswith("/usr/"):
        return []
    command = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session",
               "--clearenv", "--setenv", "PYTHONHASHSEED", "0",
               "--ro-bind", "/usr", "/usr",
               "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib64", "/lib64",
               "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/home",
               "--ro-bind", HERE, "/engine",
               *(["--ro-bind", LIBS, "/libs"] if LIBS else []), "--chdir", "/tmp"]
    works = subprocess.run(command + ["/usr/bin/true"], capture_output=True)
    return command if works.returncode == 0 else []


def run(job, recorder="recorder.py"):
    inside = box()
    script = "/engine/" + recorder if inside else os.path.join(HERE, recorder)
    job = {**job, "libs": LIBS and ("/libs" if inside else LIBS)}
    try:
        done = subprocess.run(
            inside + [PYTHON, "-I", script],
            input=json.dumps(job), capture_output=True, text=True,
            timeout=SECONDS, preexec_fn=limits)
        return json.loads(done.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return {"steps": [], "results": [], "output": "", "stopped": True,
                "error": {"type": "TimeUp", "line": None,
                          "message": "The code ran too long or used too much memory."}}


def record(code, skip=()):
    return run({"mode": "record", "code": code, "skip": list(skip)})


def check(code, function, tests, data=None):
    return run({"mode": "check", "code": code, "function": function, "tests": tests, "data": data})


def record_shell(code, files):
    """Run Linux commands in a pretend home folder that holds `files`."""
    if not box():
        return {"steps": [], "output": "", "stopped": False,
                "error": {"type": "NoBox", "line": None,
                          "message": "Linux commands only run inside the locked box"}}
    return run({"code": code, "files": files}, "shell_recorder.py")
