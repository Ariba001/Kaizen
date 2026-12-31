"""THE LEVEL LOADER: every folder inside levels/ is one level."""
import json
import os
import random
import re

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "levels")


# The big sections of the course, and the chapters inside them.
SECTIONS = {
    "Foundations": ["Python basics", "Data structures", "Linux"],
    "Python for data and AI": ["NumPy", "pandas", "Matplotlib", "scikit-learn", "PyTorch"],
    "AI, machine learning and reinforcement learning": ["The maths you need", "Machine learning",
                                                        "Deep learning"],
}

# Levels hide the steps that build an object, so the story stays short.
HIDE = ("__init__",)


def read(level, name):
    with open(os.path.join(FOLDER, level, name), encoding="utf-8") as f:
        return f.read()


def load(level):
    info = json.loads(read(level, "level.json"))
    info.setdefault("language", "python")
    info["id"] = level
    info["section"] = next(s for s, chapters in SECTIONS.items() if info["chapter"] in chapters)
    return info


def all_levels():
    return [load(name) for name in sorted(os.listdir(FOLDER))
            if os.path.exists(os.path.join(FOLDER, name, "level.json"))]


def read_code(info, name):
    """The level's 'watch', 'broken', 'solution'... program."""
    return read(info["id"], name + (".sh" if info["language"] == "shell" else ".py"))


def fresh(info, rng=random):
    """The level with different values, so it can't be memorised."""
    code = read_code(info, "watch")
    chosen = [(swap["find"], rng.choice(swap["options"])) for swap in info["swap"]]
    if info["language"] == "shell":
        return swap_shell(code, info["files"], info["meaning"], chosen)
    for find, new in chosen:
        code = code.replace(find, new, 1)
    return code, None, info["meaning"]


def swap_shell(code, files, meaning, chosen):
    """A file name appears in the commands, the files and the explanations, so
    a new name has to replace the old one in all three."""
    for find, new in chosen:
        # Whole words only, or swapping "hat" would also change "that".
        word = re.compile(rf"(?<!\w){re.escape(find)}(?!\w)")
        code = word.sub(new, code)
        files = {word.sub(new, path): text and word.sub(new, text)
                 for path, text in files.items()}
        meaning = [word.sub(new, line) for line in meaning]
    return code, files, meaning
