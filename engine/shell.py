"""THE SHELL TEACHER: questions, stories and checks for the Linux levels.

It does for commands what questions.py does for Python. The right answer is
always read from the next snapshot. The wrong ones come from common mix-ups.
"""
import random
import re
import shlex

from engine import hints, sandbox
from engine.questions import make_choices

# command -> (the skill it exercises, what it does, how hard it is)
COMMANDS = {
    "pwd": ("folders", "says which folder you are in", 12),
    "ls": ("folders", "lists what is in a folder", 18),
    "cd": ("folders", "walks to another folder", 22),
    "mkdir": ("new files", "makes a folder", 20),
    "touch": ("new files", "makes an empty file", 20),
    "echo": ("new files", "says its words back", 24),
    "cp": ("copy and move", "makes a copy", 28),
    "mv": ("copy and move", "moves or renames", 28),
    "rm": ("copy and move", "deletes for good", 28),
    "cat": ("reading files", "shows a whole file", 22),
    "head": ("reading files", "shows the first lines", 26),
    "tail": ("reading files", "shows the last lines", 26),
    "wc": ("reading files", "counts lines, words or letters", 30),
    "grep": ("searching", "keeps the lines that match", 34),
    "sort": ("pipes", "puts lines in order", 36),
    "uniq": ("pipes", "drops repeats that are next to each other", 40),
    "chmod": ("permissions", "changes who may do what", 42),
}


def about(command):
    """The skill, the explanation and the difficulty of one command."""
    name = command.split()[0]
    if name.startswith("./"):
        return "permissions", "runs the program in that file", 36
    skill, does, hard = COMMANDS.get(name, ("folders", "runs", 30))
    if "|" in command:
        skill, hard = "pipes", 32 + 6 * command.count("|")
    elif "*" in command:
        skill, hard = "wildcards", hard + 10
    return skill, does, hard


# ---------- reading a snapshot ----------

def by_path(step):
    return {f["path"]: f for f in step["files"]}


def names_in(step, folder):
    """The names directly inside a folder. '' is the home folder."""
    start = folder + "/" if folder else ""
    return [f["path"][len(start):] + ("/" if f["kind"] == "folder" else "")
            for f in step["files"]
            if f["path"].startswith(start) and "/" not in f["path"][len(start):]]


def parent(path):
    return path.rpartition("/")[0]


def place(folder):
    return "~/" + folder if folder else "~"


def listing(names):
    return "  ".join(names) if names else "(nothing)"


def changes(old, new):
    """What is different between two snapshots, in plain sentences."""
    said = []
    if old["folder"] != new["folder"]:
        said.append(f"You walked from {old['folder']} to {new['folder']}")
    before, after = by_path(old), by_path(new)
    gone = {f["id"]: p for p, f in before.items() if p not in after}
    for path, f in after.items():
        was = before.get(path)
        if was is None and f["id"] in gone:
            origin = gone.pop(f["id"])
            if parent(origin) in before and parent(origin) not in after:
                continue                      # it only moved along with its folder
            said.append(f"{origin} is now {path}")
        elif was is None:
            said.append(f"{path} is new")
        elif was.get("text") != f.get("text") and None not in (was.get("text"), f.get("text")):
            said.append(f"The text inside {path} changed")
        if was and was["mode"] != f["mode"]:
            said.append(f"The permissions of {path} went from {was['mode']} to {f['mode']}")
    said += [f"{path} is gone" for path in gone.values()]
    return ". ".join(said) + "." if said else ""


# ---------- the questions ----------

def shows_date(step):
    """'ls -l' shows today's date, so it would not be fair to ask about it."""
    return bool(re.search(r"\bls -\w*l", step["command"]))


def text_answers(step, steps, answer):
    """Other things this command might have printed."""
    wrong = []
    lines = answer.split("\n")
    number = re.match(r"\s*(\d+)(.*)$", answer, re.S)
    shows_text = step["command"].split()[0] in ("cat", "echo", "head", "tail")
    if number and len(lines) == 1 and not shows_text:
        n, rest = int(number[1]), number[2]
        wrong += [(f"{n + 1}{rest}", "off-by-one"), (f"{max(0, n - 1)}{rest}", "off-by-one"),
                  (f"{n + 2}{rest}", "off-by-one")]
    elif step["command"].split()[0] == "pwd":
        folders = [""] + [f["path"] for f in step["files"] if f["kind"] == "folder"]
        wrong += [("/home/you" + ("/" + f if f else ""), "wrong-place") for f in folders]
    elif step["command"].split()[0] == "ls":
        folders = [""] + [f["path"] for f in step["files"] if f["kind"] == "folder"]
        wrong += [("  ".join(n.rstrip("/") for n in names_in(step, f)), "wrong-place")
                  for f in folders if names_in(step, f)]
    else:
        for f in step["files"]:
            words = step["command"].split()
            if f.get("text") and any(f["path"].endswith(w) for w in words):
                whole = f["text"].strip("\n").split("\n")
                size = len(lines)
                wrong += [("\n".join(part), "wrong-lines") for part in (
                    whole[:size], whole[-size:], whole, whole[:size + 1], whole[1:], whole[:1]) if part]
        if len(lines) > 1:
            wrong += [("\n".join(lines[::-1]), "wrong-order"), ("\n".join(lines[:-1]), "wrong-lines")]
    # What other commands printed, and what other files say.
    wrong += [(s["printed"].strip("\n"), "mixed-up") for s in steps
              if s.get("printed", "").strip() and not s["failed"] and not shows_date(s)]
    wrong += [(f["text"].strip("\n"), "mixed-up") for f in step["files"] if f.get("text", "")]
    return [(text, why) for text, why in wrong if text.strip()]


def make_questions(recording, rng=random):
    """Every fair question we can ask about these commands."""
    steps, found = recording["steps"], []

    def add(kind, i, prompt, answer, wrong, extra=0):
        # Two answers that differ only in spaces look the same, so keep one.
        seen, fair = {tuple(answer.split())}, []
        for text, mistake in wrong:
            if tuple(text.split()) not in seen:
                seen.add(tuple(text.split()))
                fair.append((text, mistake))
        choices = make_choices(answer, fair, rng)
        if choices:
            skill, _, hard = about(steps[i]["command"])
            found.append({"kind": kind, "step": i, "reveal": i + 1,
                          "line": steps[i]["line"], "prompt": prompt, "choices": choices,
                          "skill": skill, "difficulty": min(95, hard + extra)})

    for i, (step, after) in enumerate(zip(steps, steps[1:])):
        if step["failed"]:
            continue
        before, now = by_path(step), by_path(after)

        if step["folder"] != after["folder"]:
            folders = [f["path"] for f in step["files"] if f["kind"] == "folder"]
            wrong = [(step["folder"], "stale"), ("~", "wrong-place")]
            wrong += [(place(f), "wrong-place") for f in folders]
            add("folder", i, "Where will you be after this line?", after["folder"], wrong)

        printed = step["printed"].strip("\n")
        if printed.strip() and not shows_date(step) and len(printed.split("\n")) <= 8:
            add("output", i, "What will this line print?", printed,
                text_answers(step, steps, printed))

        # Which files are in each folder that changed?
        touched = []
        for path in list(before) + list(now):
            home = parent(path)
            if (path in before) != (path in now) and home not in touched and (not home or home in now):
                touched.append(home)
        for home in touched[:2]:
            old, new = names_in(step, home), names_in(after, home)
            both = sorted(set(old) | set(new))
            wrong = [(listing(old), "stale"), (listing(both), "still-there"),
                     (listing([n for n in new if n in old]), "still-there")]
            wrong += [(listing([n for n in both if n != one]), "still-there") for one in both]
            add("files", i, f"What will be in {place(home)} after this line?", listing(new), wrong, 4)

        for path, f in now.items():
            was, text = before.get(path), (f.get("text") or "").strip("\n")
            if text and ">" in step["command"] and (was or {}).get("text") != f["text"]:
                old = ((was or {}).get("text") or "").strip("\n")
                lines = text.split("\n")
                wrong = [(old, "stale"), (old and old + "\n" + text, "replace-or-add"),
                         (lines[-1], "replace-or-add"), ("(nothing)", "stale"),
                         ("\n".join(lines[::-1]), "wrong-order"), (text + "\n" + text, "replace-or-add")]
                add("text", i, f"What will {path} say after this line?", text,
                    [(t, why) for t, why in wrong if t.strip()], 4)
            if was and was["mode"] != f["mode"]:
                wrong = [(was["mode"], "stale")] + [(m, "wrong-permission") for m in (
                    "rwxrwxrwx", "rwx------", "rw-------", "r--------", "rw-r--r--", "---------")]
                add("mode", i, f"What will the permissions of {path} be?", f["mode"], wrong)
    return found


# ---------- the storyteller ----------

def tell_story(recording):
    """One plain sentence per step: what just changed, and what comes next."""
    steps, stories = recording["steps"], []
    for i, step in enumerate(steps):
        changed = "You start in your home folder, which is written as ~."
        if i:
            last = steps[i - 1]
            changed = changes(last, step)
            if last["failed"]:
                changed = f"{hints.hint_for_shell(last['printed'])} {changed}".strip()
            elif not changed:
                lines = last["printed"].strip().split("\n")
                changed = ("Nothing changed." if not lines[0] else
                           f"It printed: {lines[0]}" if len(lines) == 1 else
                           f"It printed {len(lines)} lines. They are in the terminal.")
        if step["event"] == "return":
            coming = "That was the last command."
        else:
            coming = f"Next: {step['command'].split()[0]} {about(step['command'])[1]}."
        stories.append({"changed": changed, "next": coming})
    return stories


# ---------- checking the player's commands ----------

def first_difference(got, test):
    """Compare the end of the player's run with what the test wants.
    Returns one helpful sentence, or None if everything matches."""
    end, files = got["steps"][-1], by_path(got["steps"][-1])
    if "files" in test["want"]:
        want = {}
        for path, text in test["want"]["files"].items():
            want[path.rstrip("/")] = text
            while parent(path.rstrip("/")):       # a/b.txt also needs folder a
                path = parent(path.rstrip("/"))
                want.setdefault(path, None)
        for path, text in want.items():
            if path not in files:
                return f"{path} is missing."
            if (files[path]["kind"] == "folder") != (text is None):
                return f"{path} should be a {'folder' if text is None else 'file'}."
            if text is not None and (files[path]["text"] or "").strip() != text.strip():
                return f"{path} exists, but the text inside isn't right."
        for path in files:
            if path not in want:
                return f"{path} shouldn't be there at the end."
    for path, mode in test["want"].get("modes", {}).items():
        if path not in files:
            return f"{path} is missing."
        if files[path]["mode"] != mode:
            return f"{path} has the permissions {files[path]['mode']}, but it needs {mode}."
    if "folder" in test["want"] and end["folder"] != test["want"]["folder"]:
        return f"You ended up in {end['folder']}, not in {test['want']['folder']}."
    if "prints" in test["want"]:
        # Compare word by word, so columns and extra spaces don't matter.
        if got["output"].split() != test["want"]["prints"].split():
            return "What you printed isn't what was asked for."
    return None


def describe(test, state):
    """One side of the results table: only the things this test looks at."""
    parts, want = [], test["want"]
    if "files" in want:
        parts.append("files: " + listing(state["files"]))
    parts += [f"{path}: {state['modes'].get(path, 'missing')}" for path in want.get("modes", {})]
    # Show the text of the files that the commands had to write.
    parts += [f"{path} says: {(state['texts'][path] or '').strip()}"
              for path, text in want.get("files", {}).items()
              if text and test["files"].get(path) != text and state["texts"].get(path) is not None]
    if "folder" in want:
        parts.append(f"you are in {state['folder']}")
    if "prints" in want:
        parts.append("prints: " + (state["prints"].strip() or "(nothing)"))
    return "\n".join(parts)


def describe_goal(test):
    """What a test wants to see at the end."""
    want = test["want"]
    return describe(test, {
        "files": sorted(want.get("files", {})), "modes": want.get("modes", {}),
        "texts": want.get("files", {}), "folder": want.get("folder"),
        "prints": want.get("prints", "")})


def check(code, tests):
    """Run the player's commands once for each test, each in a fresh box."""
    results = []
    for test in tests:
        got = sandbox.record_shell(code, test["files"])
        if got["error"]:
            return {"error": got["error"], "results": []}
        end, want = got["steps"][-1] if got["steps"] else None, test["want"]
        if end is None:
            return {"results": [], "error": {"type": "NoCommands", "line": None,
                                             "message": "There are no commands yet"}}
        difference = first_difference(got, test)
        row = {"args": [listing(sorted(test["files"]))], "ok": difference is None,
               "expected": describe_goal(test),
               "got": describe(test, {
                   "files": sorted(f["path"] + ("/" if f["kind"] == "folder" else "")
                                   for f in end["files"]
                                   # a folder with things in it is clear from their names
                                   if f["kind"] == "file" or not names_in(end, f["path"])
                                   or f["path"] + "/" in want.get("files", {})),
                   "modes": {f["path"]: f["mode"] for f in end["files"]},
                   "texts": {f["path"]: f.get("text") for f in end["files"]},
                   "folder": end["folder"], "prints": got["output"]})}
        if difference:
            failed = next((s for s in got["steps"] if s.get("failed") and s["printed"]), None)
            row["hint"] = difference
            if failed:
                row["hint"] += (f" Line {failed['line']} also complained: "
                                f"{hints.hint_for_shell(failed['printed'])}")
        results.append(row)
    return {"error": None, "results": results}
