"""THE TOOLBOX: lists what one part of a level uses, and what it will ask you.

It reads the code without running it, and looks each thing up in the tables
below. The player sees the result as "What's in this part".
"""
import ast
import re

from engine import levels, shell

PYTHON = {
    "print()": "shows something on the screen",
    "len()": "counts how many items there are",
    "range()": "counts through numbers, one by one",
    "reversed()": "goes through a list from the end",
    "list()": "makes a new list from other items",
    "enumerate()": "gives each item together with its position",
    "isinstance()": "checks what kind of value something is",
    "max()": "finds the biggest value",
    "getattr()": "reads a part of an object by its name",
    "setattr()": "changes a part of an object by its name",
    ".append()": "adds an item to the end of a list",
    ".pop()": "takes an item out of a list. pop(0) takes the first one",
    ".upper()": "makes text all capitals",
    ".get()": "looks up a key, with a spare answer if it's missing",
    "np.array()": "makes an array from a list",
    "np.zeros()": "makes an array full of zeros",
    "np.arange()": "makes an array that counts up, like range",
    "np.where()": "picks one of two values for every cell",
    "np.clip()": "keeps every cell between a lowest and a highest value",
    "np.random.default_rng()": "makes a random number machine. The same seed gives the same numbers",
    ".integers()": "gives random whole numbers",
    ".sum()": "adds the cells up. For True and False, it counts the True ones",
    ".mean()": "works out the average",
    ".max()": "finds the biggest cell",
    ".argmax()": "says where the biggest cell is",
    ".all()": "is True if every cell is True",
    ".copy()": "makes a separate copy, so the first one stays safe",
    ".reshape()": "puts the same cells into new rows and columns. -1 means 'work it out'",
    ".ravel()": "flattens everything into one row",
    ".astype()": "changes the kind of number inside",
    ".shape": "how many rows and columns there are",
    ".size": "how many cells there are",
    ".dtype": "the kind of number inside",
    ".T": "flips rows and columns",
    "[ : ]": "takes a slice, from one position up to another",
    "@": "multiplies row by column and adds up",
    "for": "repeats once for each item",
    "while": "repeats as long as its condition is true",
    "if": "runs lines only when its condition is true",
    "def": "makes a function, which is code with a name",
    "return": "hands an answer back from a function",
    "class": "describes a new kind of object",
}
KEYWORDS = {ast.For: "for", ast.While: "while", ast.If: "if",
            ast.FunctionDef: "def", ast.Return: "return", ast.ClassDef: "class"}

SYMBOLS = {
    ">": "sends the words into a file, and wipes it first",
    ">>": "adds the words to the end of a file",
    "|": "hands what one command prints to the next command",
    "*": "stands for any letters in a file name",
    "..": "means the folder above",
}
OPTIONS = {
    "ls -l": "shows the long list, with permissions",
    "mkdir -p": "makes every missing folder in the path",
    "cp -r": "copies a folder and everything in it",
    "head -n": "says how many lines to show",
    "tail -n": "says how many lines to show",
    "wc -l": "counts lines",
    "uniq -c": "counts the repeats",
    "sort -r": "puts the biggest or last first",
    "sort -n": "sorts by number",
    "grep -i": "ignores capital letters",
    "grep -c": "counts the matching lines",
    "grep -v": "shows the lines that don't match",
    "grep -n": "shows line numbers",
    "grep -r": "searches a whole folder",
}


def python_tools(code):
    tree, found = ast.parse(code), {}
    made_here = {n.name: type(n) for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    nodes = [n for n in ast.walk(tree) if hasattr(n, "lineno")]
    if any(isinstance(n, ast.Slice) for n in nodes):
        found["[ : ]"] = PYTHON["[ : ]"]
    for node in sorted(nodes, key=lambda n: (n.lineno, n.col_offset)):
        if type(node) in KEYWORDS:
            name = KEYWORDS[type(node)]
            found[name] = PYTHON[name]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.MatMult):
            found["@"] = PYTHON["@"]
        elif isinstance(node, ast.Attribute) and f".{node.attr}" in PYTHON:
            found[f".{node.attr}"] = PYTHON[f".{node.attr}"]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            whole = ast.unparse(node.func)
            name = f"{whole}()" if whole.startswith("np.") else f".{node.func.attr}()"
            found[name] = PYTHON.get(name, "is something this value can do")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id + "()"
            found[name] = PYTHON.get(name, "makes a new object of that kind"
                                     if made_here.get(node.func.id) is ast.ClassDef
                                     else "is a function made in this program")
    return found


def shell_tools(code):
    found = {}
    for line in code.split("\n"):
        if line.strip().startswith("#"):
            continue
        plain = re.sub(r'"[^"]*"', '""', line)       # ignore words inside quotes
        for part in plain.split("|"):
            words = part.split()
            if not words:
                continue
            name = words[0]
            found[name] = shell.about(name)[1]
            for word in words[1:]:
                if re.fullmatch(r"-[a-z]+", word):
                    for letter in word[1:]:
                        option = f"{name} -{letter}"
                        if option in OPTIONS:
                            found[option] = OPTIONS[option]
        for symbol in (">>", ">", "|", "*", ".."):
            if symbol in plain and not (symbol == ">" and ">>" in plain):
                found[symbol] = SYMBOLS[symbol]
    return found


def tools(language, *codes):
    """Everything used in these pieces of code, each one listed once."""
    found = {}
    for code in codes:
        found.update((shell_tools if language == "shell" else python_tools)(code))
    return [{"name": name, "does": does} for name, does in found.items()]


def call(info, stage, test):
    """The line of Python that runs one test, such as undo(['a', 'b'])."""
    def write(value):
        return f"np.array({value!r})" if info.get("arrays") and isinstance(value, list) else repr(value)
    return f"{info[stage]['function']}({', '.join(write(a) for a in test['args'])})"


def test_asks(info, stage):
    """What the tests will try, in words."""
    task = info[stage]
    if info["language"] != "shell":
        return [f"{call(info, stage, t)} should give {t['expect']!r}" for t in task["tests"]]
    asks = []
    for test in task["tests"]:
        start = shell.listing(sorted(test["files"]))
        asks.append(f"Start with: {start}\n" + shell.describe_goal(test))
    return asks


def parts(info):
    """For each stage: the tools it uses and the things it asks. Predict makes
    new questions every round, so the browser adds those itself."""
    language, watch = info["language"], levels.read_code(info, "watch")
    cards = info["lesson"]
    return {
        "learn": {"tools": tools(language, *[c["code"] for c in cards]),
                  "asks": [c["ask"] for c in cards]},
        "watch": {"tools": tools(language, watch), "asks": []},
        "predict": {"tools": tools(language, watch), "asks": []},
        "fix": {"tools": tools(language, levels.read_code(info, "broken")),
                "asks": test_asks(info, "fix")},
        # The Write page is almost empty, so list what this level has taught.
        "write": {"tools": tools(language, watch), "asks": test_asks(info, "write")},
    }
