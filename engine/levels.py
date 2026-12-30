"""THE LEVEL LOADER: every folder inside levels/ is one level."""
import json
import os
import random

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "levels")


# Levels hide the steps that build an object, so the story stays short.
HIDE = ("__init__",)


def read(level, name):
    with open(os.path.join(FOLDER, level, name), encoding="utf-8") as f:
        return f.read()


def load(level):
    info = json.loads(read(level, "level.json"))
    info["id"] = level
    return info


def all_levels():
    return [load(name) for name in sorted(os.listdir(FOLDER))
            if os.path.exists(os.path.join(FOLDER, name, "level.json"))]


def fresh_code(level, rng=random):
    """The level's program with different values, so it can't be memorised."""
    info, code = load(level), read(level, "watch.py")
    for swap in info["swap"]:
        code = code.replace(swap["find"], rng.choice(swap["options"]), 1)
    return code
