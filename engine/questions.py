"""THE QUESTION MAKER: turns a recording into "what happens next?" questions.

Nothing here guesses. The right answer is always read from the next snapshot.
The wrong answers are built from common mistakes, and each one carries a label
(like "off-by-one"), so a wrong click tells us what was misunderstood.
"""
import ast
import json
import random
import re

from engine import chart_questions, slips

BLOCKS = (ast.If, ast.For, ast.While, ast.FunctionDef, ast.ClassDef, ast.With, ast.Try)


# ---------- reading the code ----------

class CodeMap:
    """Knows what kind of statement sits on every line."""

    def __init__(self, code):
        self.tree = ast.parse(code)
        self.lines = code.split("\n")
        self.statement = {}     # line -> statement that starts there
        self.after = {}         # line -> line of the statement that follows it
        self.function_of = {}   # line -> the function around it
        self.in_loop = set()    # lines that sit inside a loop
        self._walk(self.tree.body, None, False)
        self.functions = {n.name for n in ast.walk(self.tree)
                          if isinstance(n, ast.FunctionDef)}

    def _walk(self, body, function, in_loop):
        for i, node in enumerate(body):
            self.statement[node.lineno] = node
            self.function_of[node.lineno] = function
            if in_loop:
                self.in_loop.add(node.lineno)
            if i + 1 < len(body):
                self.after[node.lineno] = body[i + 1].lineno
            inner = node if isinstance(node, ast.FunctionDef) else function
            loop = in_loop or isinstance(node, (ast.For, ast.While))
            if isinstance(node, ast.FunctionDef):
                loop = False
            for part in ("body", "orelse", "finalbody"):
                self._walk(getattr(node, part, []) or [], inner, loop)
            for handler in getattr(node, "handlers", []):
                self._walk(handler.body, inner, loop)

    def text(self, line):
        return self.lines[line - 1].strip() if 0 < line <= len(self.lines) else ""

    def calls(self, node):
        return {n.func.id for n in ast.walk(node)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}

    def pointers(self):
        """Which variables are used as positions in which list: items[i]."""
        found = {}
        for n in ast.walk(self.tree):
            if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name):
                for part in ast.walk(n.slice):
                    if isinstance(part, ast.Name):
                        found.setdefault(n.value.id, set()).add(part.id)
        return {name: sorted(v) for name, v in found.items()}


def skill_for(code_map, line, value=None):
    """Which skill does this line exercise?"""
    node = code_map.statement[line]
    function = code_map.function_of.get(line)
    if isinstance(node, (ast.For, ast.While)):
        return "loops"
    if isinstance(node, ast.If):
        return "conditions"
    called = code_map.calls(node)
    if function is not None and function.name in called:
        return "recursion"
    if isinstance(node, ast.Return):
        if function is not None and function.name in code_map.calls(function):
            return "recursion"
        return "functions"
    if called & code_map.functions:
        return "functions"
    kinds = {type(n) for n in ast.walk(node)}
    if value and value.startswith("{") or ast.Dict in kinds:
        return "dictionaries"
    if value and value.startswith("[") or ast.Subscript in kinds or ast.List in kinds:
        return "lists"
    if value and value[0] in "'\"":
        return "strings"
    if line in code_map.in_loop and isinstance(node, ast.AugAssign):
        return "loops"
    return "variables"


def difficulty_for(code_map, line, base, skill, depth):
    """A rough 5-95 score: more operations and deeper calls are harder."""
    node = code_map.statement[line]
    header = getattr(node, "test", None) or getattr(node, "iter", None) or node
    operations = sum(isinstance(n, (ast.BinOp, ast.Compare, ast.BoolOp, ast.Call,
                                    ast.Subscript)) for n in ast.walk(header))
    extra = {"recursion": 20, "dictionaries": 8, "lists": 8, "functions": 5}.get(skill, 0)
    return max(5, min(95, base + operations * 5 + extra + 5 * max(0, depth - 1)))


# ---------- reading the recording ----------

def show(value, heap, depth=0):
    """Write a recorded value the way Python would print it."""
    if value is None:
        return None
    if "text" in value:
        return value["text"]
    thing = heap.get(value["ref"]) or heap.get(str(value["ref"]))
    if thing is None or depth > 3:
        return "..."
    if thing["kind"] == "array":
        return show_array(thing)
    if thing["kind"] == "table":
        return show_table(thing)
    items = [(k, show(v, heap, depth + 1)) for k, v in thing["items"]]
    if thing["kind"] == "dict":
        return "{" + ", ".join(f"{k}: {v}" for k, v in items) + "}"
    inside = ", ".join(v for _, v in items)
    if thing["type"] == "tuple":
        return f"({inside},)" if len(items) == 1 else f"({inside})"
    if thing["kind"] == "set":
        return "{" + inside + "}" if items else "set()"
    if thing["kind"] == "list":
        return f"[{inside}]"
    return thing["type"] + "(" + ", ".join(f"{k}={v}" for k, v in items) + ")"


def show_rows(rows):
    """[[1, 2], [3, 4]] with one row on each line, in tidy columns."""
    wide = max((len(c) for row in rows for c in row), default=0)
    return "[" + ",\n ".join("[" + ", ".join(c.rjust(wide) for c in row) + "]" for row in rows) + "]"


def rows_of(array):
    """The cells of a 2D array, row by row."""
    wide = array["shape"][1]
    return [array["cells"][i * wide:(i + 1) * wide] for i in range(array["shape"][0])]


def show_array(array):
    if array["cells"] is None or array["size"] > 25:
        return f"an array of shape {show_shape(array)}..."    # too big to ask about
    if len(array["shape"]) == 2:
        return show_rows(rows_of(array))
    return "[" + ", ".join(array["cells"]) + "]"


def show_table(table, rows=None):
    """A table as tidy text, like print() shows it. `rows` can replace its rows."""
    if table["rows"] is None or table["size"] > 24:
        return f"a table of shape {show_shape(table)}..."       # too big to ask about
    rows = [[label, *row] for label, row in zip(table["index"], table["rows"])] if rows is None else rows
    if len(table["shape"]) == 1:
        lines = rows                      # a Series has no column names on top
    else:
        lines = [["", *table["columns"]], *rows]
    wide = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))] if lines else []
    return "\n".join("  ".join(cell.rjust(w) for cell, w in zip(line, wide)).rstrip() for line in lines) or "(no rows)"


def table_words(table):
    """A table in a few words, for the story."""
    if len(table["shape"]) == 1:
        if table["rows"] is not None and table["size"] <= 6:
            return "{" + ", ".join(f"{i}: {r[0]}" for i, r in zip(table["index"], table["rows"])) + "}"
        return f"a column with {table['size']} values"
    rows, columns = table["shape"]
    missing = sum(row.count("NaN") for row in table["rows"] or [])
    return (f"a table with {rows} row{'s' * (rows != 1)} and {columns} column{'s' * (columns != 1)}"
            + (f" ({missing} missing)" if missing else ""))


def show_shape(array):
    sizes = ", ".join(map(str, array["shape"]))
    return f"({sizes},)" if len(array["shape"]) == 1 else f"({sizes})"


def variables(step):
    """The variables of the function that is running right now, as text."""
    return {name: show(v, step["heap"]) for name, v in step["frames"][-1]["vars"].items()}


def look_up(value, heap):
    """Follow a reference to the thing it points at."""
    return heap.get(value.get("ref")) or heap.get(str(value.get("ref")))


def is_object(value, heap):
    thing = look_up(value, heap)
    return bool(thing) and thing["kind"] == "object"


def brief(value, heap):
    """A short name for an object, such as: Clue 'tree'."""
    if look_up(value, heap) and look_up(value, heap)["kind"] == "table":
        return table_words(look_up(value, heap))
    if not is_object(value, heap):
        return re.sub(r"\[ +", "[", show(value, heap).replace("\n", "")).removesuffix("...") if (
            "ref" in value and look_up(value, heap)["kind"] == "array") else show(value, heap)
    thing = look_up(value, heap)
    first = thing["items"][0][1] if thing["items"] else None
    return thing["type"] + (f" {first['text']}" if first and "text" in first else "")


def slopes(step):
    """{name: slope} for every PyTorch tensor that collects one."""
    found = {}
    for name, value in step["frames"][-1]["vars"].items():
        slope = value.get("grad") or (look_up(value, step["heap"]) or {}).get("grad")
        if slope:
            found[name] = slope
    return found


def facts(step):
    """Everything worth telling: each variable, and what each object holds."""
    found, heap = {}, step["heap"]
    for name, value in step["frames"][-1]["vars"].items():
        found[name] = brief(value, heap)
        if is_object(value, heap):
            for key, item in look_up(value, heap)["items"]:
                found[f"{name}.{key}"] = brief(item, heap)
    for name, slope in slopes(step).items():
        found[f"{name}.grad"] = slope
    return found


def news(old, new):
    """The facts that changed. A new object is one piece of news, not three."""
    parts = []
    for name, text in new.items():
        owner = name.split(".")[0]
        if old.get(name) == text or (owner != name and old.get(owner) != new[owner]):
            continue
        parts.append(f"{name} is now {text}" if name not in old
                     else f"{name} changed from {old[name]} to {text}")
    return ". ".join(parts) + "." if parts else ""


def next_in_same_function(steps, i):
    """The next snapshot of the same function call, skipping calls it makes."""
    me = steps[i]["frames"][-1]["id"]
    for j in range(i + 1, len(steps)):
        if steps[j]["frames"][-1]["id"] == me:
            return j
    return None


# ---------- building wrong answers ----------

def as_number(text):
    try:
        return int(text)
    except (TypeError, ValueError):
        try:
            return float(text)
        except (TypeError, ValueError):
            return None


def wrong_values(answer, before, others):
    """Believable wrong answers, most telling first: [(text, mistake), ...]"""
    wrong = []
    if before is not None:
        wrong.append((before, "stale"))
    number = as_number(answer)
    if number is not None:
        if isinstance(number, float) and 0 < number < 1:      # a chance, or a part of something
            wrong += [(repr(round(1 - number, 4)), "flipped"), (repr(round(number / 2, 4)), "wrong-math")]
        else:
            wrong += [(repr(round(n, 6)), "off-by-one") for n in (number + 1, number - 1)]
        wrong += [(o, "mixed-up") for o in others if as_number(o) is not None]
        old = as_number(before)
        if old is not None:
            wrong.append((repr(number + old), "wrong-math"))
        wrong.append((repr(number * 2 if number else 2), "wrong-math"))
    elif answer in ("True", "False"):
        wrong.append(("False" if answer == "True" else "True", "flipped"))
        wrong.append(("None", "wrong-type"))
    elif answer.startswith("["):
        try:
            items = ast.literal_eval(answer)
            if items:
                wrong += [(repr(items[:-1]), "off-by-one"), (repr(items[::-1]), "wrong-order"),
                          (repr(items[1:]), "off-by-one")]
        except (ValueError, SyntaxError):
            pass
    elif answer[:1] in "'\"":
        wrong += [(o, "mixed-up") for o in others if o[:1] in "'\""]
        try:
            text = ast.literal_eval(answer)
            wrong += [(repr(text[::-1]), "wrong-order"), (repr(text[:-1]), "off-by-one"),
                      (repr(text + text[-1:]), "off-by-one")]
        except (ValueError, SyntaxError):
            pass
    elif answer.startswith("{"):
        try:
            items = ast.literal_eval(answer)
            if isinstance(items, dict) and items:
                last = list(items)[-1]
                wrong.append((repr({k: v for k, v in items.items() if k != last}), "stale"))
                if isinstance(items[last], int):
                    wrong.append((repr({**items, last: items[last] + 1}), "off-by-one"))
        except (ValueError, SyntaxError):
            pass
    return wrong


def fair_slope(slope):
    """Not None, not broken (nan or inf), and not too long to read."""
    return slope != "None" and not re.search(r"nan|inf|\.\.\.", slope, re.I) and slope.count(",") < 6


def wrong_slopes(name, slope, old):
    """Believable wrong slopes. The usual surprise: a new slope is added to the old one."""
    if slope.startswith("["):
        new, was = json.loads(slope), old.get(name)
        each = lambda work: json.dumps(slips.pair_up(lambda a, _: round(work(a), 4) + 0.0, new, 0))
        wrong = [(json.dumps(slips.pair_up(lambda a, b: round(a - b, 4) + 0.0, new, json.loads(was))), "adds-up"),
                 (was, "stale")] if was.startswith("[") else [("None", "stale")]
        return wrong + [(each(lambda a: -a), "flipped"), (each(lambda a: a / 2), "wrong-math"), (each(lambda a: a + 1), "wrong-math")]
    number, before = as_number(slope), as_number(old.get(name))
    text = lambda n: repr(round(float(n), 4))
    wrong = []
    if before is not None:
        wrong += [(text(number - before), "adds-up")] if number else []       # 0.0 means it was wiped
        wrong.append((text(before), "stale"))
    elif slope != "None":
        wrong.append(("None", "stale"))
    wrong += [(s, "mixed-up") for n, s in old.items() if n != name and as_number(s) is not None]
    return wrong + [(text(-number), "flipped"), (text(number / 2), "wrong-math"), (text(number + 1), "wrong-math")]


def wrong_shapes(array, others):
    """Shapes that people mix up with this one."""
    shape, size = array["shape"], array["size"]
    options = [shape[::-1], [size], [1, *shape], [*shape, 1], [n + 1 for n in shape]]
    wrong = [(show_shape(o), "mixed-up") for o in others]
    return wrong + [(show_shape({"shape": o}), "wrong-shape") for o in options]


def wrong_arrays(node, name, step, after):
    """Believable wrong arrays: the other direction, the cells next door..."""
    array = look_up(after["frames"][-1]["vars"][name], after["heap"])
    before = {n: look_up(v, step["heap"]) for n, v in step["frames"][-1]["vars"].items() if "ref" in v}
    before = {n: a for n, a in before.items() if a["kind"] == "array" and a["cells"]}
    wrong = []
    if name in before:
        wrong.append((show_array(before[name]), "stale"))
    # sum(axis=0) and sum(axis=1) are easy to mix up, so offer the other one.
    axis = step.get("axis")
    if axis and axis["name"] in before and len(before[axis["name"]]["shape"]) == 2:
        rows = [[float(c) for c in row] for row in rows_of(before[axis["name"]])]
        other = rows if axis["axis"] == 0 else list(zip(*rows))
        method = next((n.func.attr for n in ast.walk(node) if isinstance(n, ast.Call)
                       and isinstance(n.func, ast.Attribute)), "")
        work = {"sum": sum, "max": max, "min": min, "mean": lambda r: sum(r) / len(r)}.get(method)
        if work:
            whole = all("." not in c for c in array["cells"])
            wrong.append(("[" + ", ".join(repr(int(work(r)) if whole else round(work(r), 4))
                                          for r in other) + "]", "wrong-axis"))
    # Slices: the cells one step further on.
    for source, picked in step.get("picks", {}).items():
        if source in before and len(picked) == array["size"] < before[source]["size"]:
            cells, total = before[source]["cells"], before[source]["size"]
            for move in (1, -1, before[source]["shape"][-1]):
                wrong.append((show_array({**array, "cells": [cells[(c + move) % total] for c in picked]}),
                              "wrong-cells"))
    cells = array["cells"] or []
    if len(array["shape"]) == 2:
        rows = rows_of(array)
        wrong += [(show_rows([list(r) for r in zip(*rows)]), "wrong-shape"),
                  (show_rows(rows[::-1]), "wrong-order"), (show_rows([r[::-1] for r in rows]), "wrong-order")]
    elif set(cells) <= {"True", "False"}:
        flip = {"True": "False", "False": "True"}
        wrong += [(show_array({**array, "cells": [flip[c] for c in cells]}), "flipped"),
                  (show_array({**array, "cells": cells[::-1]}), "wrong-order"),
                  (show_array({**array, "cells": cells[:-1] + [flip[c] for c in cells[-1:]]}), "flipped")]
    else:
        if len(cells) == 1 and cells[0] in ("0", "1"):      # a yes or no from a model
            wrong.append((show_array({**array, "cells": ["1" if cells[0] == "0" else "0"]}), "flipped"))
        wrong += [(show_array({**array, "cells": cells[::-1]}), "wrong-order"),
                  (show_array({**array, "cells": cells[:-1]}), "off-by-one"),
                  (show_array({**array, "cells": cells[1:]}), "off-by-one")]
        if cells:
            if as_number(cells[-1]) is not None:            # not a word
                wrong.append((show_array({**array, "cells": cells[:-1] + [repr(as_number(cells[-1]) + 1)]}), "wrong-math"))
    return wrong + [(show_array(a), "mixed-up") for a in before.values()]


def wrong_tables(node, name, step, after):
    """Believable wrong tables: the rows that should go, the wrong order..."""
    table = look_up(after["frames"][-1]["vars"][name], after["heap"])
    before = {n: look_up(v, step["heap"]) for n, v in step["frames"][-1]["vars"].items() if "ref" in v}
    before = {n: t for n, t in before.items() if t["kind"] == "table" and t["rows"] is not None}
    rows = [[label, *row] for label, row in zip(table["index"], table["rows"])]
    wrong = []
    # Picked some rows? Then offer the rows that were left out, or one row too many.
    for source, cells in step.get("picks", {}).items():
        origin = before.get(source)
        if not origin:
            continue
        if len(table["shape"]) == 1 and table["index"] == origin["columns"]:
            wrong += [(show_table(table, [list(pair) for pair in zip(origin["columns"], r)]), "wrong-rows")
                      for r in origin["rows"]]            # one whole row: offer the others
        if [c for c in table["columns"] if c not in origin["columns"]]:
            continue
        spots = [origin["columns"].index(c) for c in table["columns"]]
        part = [[i, *[r[s] for s in spots]] for i, r in zip(origin["index"], origin["rows"])]
        kept = [r for r in part if r[0] in table["index"]]
        left_out = [r for r in part if r[0] not in table["index"]]
        wrong += [(show_table(table, left_out), "wrong-rows")] if left_out else []
        wrong += [(show_table(table, kept + [r]), "wrong-rows") for r in left_out[:1]]
        wrong.append((show_table(table, kept), "wrong-order"))
    # Grouped? Then offer the other ways of squashing a group into one number.
    groups = step.get("groups")
    if groups and groups["name"] in before and len(table["shape"]) == 1:
        origin = before[groups["name"]]
        for c, column in enumerate(origin["columns"]):
            values = [r[c] for r in origin["rows"]]
            if not all(as_number(v) is not None for v in values):
                continue
            sorts = [[as_number(v) for v, g in zip(values, groups["codes"]) if g == k] for k in range(len(rows))]
            for work in (sum, max, min, len, lambda g: round(sum(g) / len(g), 4)):
                tried = [work(g) for g in sorts if g]
                if len(tried) == len(rows):
                    if "." in rows[0][1]:
                        tried = [float(t) for t in tried]
                    wrong.append((show_table(table, [[r[0], repr(t)] for r, t in zip(rows, tried)]), "wrong-group"))
    # Joined? Then offer the join that keeps, or drops, the rows without a partner.
    match = step.get("match")
    if match:
        full = [r for r in rows if "NaN" not in r]
        if full != rows:
            wrong.append((show_table(table, full), "wrong-join"))
        left = before.get(match["left"])
        if left and len(set(match["from"])) < len(left["rows"]):
            lost = next(i for i in range(len(left["rows"])) if i not in match["from"])
            known = dict(zip(left["columns"], left["rows"][lost]))
            wrong.append((show_table(table, rows + [[str(len(rows)), *[known.get(c, "NaN") for c in table["columns"]]]]), "wrong-join"))
    if "NaN" in {c for t in before.values() for r in t["rows"] for c in r}:
        wrong += [(show_table(table, [r for r in rows if "0.0" not in r]), "wrong-rows")]
    wrong += [(show_table(table, rows[::-1]), "wrong-order"), (show_table(table, rows[:-1]), "wrong-rows"),
              (show_table(table, rows[1:]), "wrong-rows")]
    return wrong + [(show_table(t), "mixed-up") for t in before.values() if len(t["shape"]) == len(table["shape"])]


def neighbours(node, step, answer):
    """One value came out of a table, so offer the values next to it."""
    tables = {n: look_up(v, step["heap"]) for n, v in step["frames"][-1]["vars"].items() if "ref" in v}
    tables = {n: t for n, t in tables.items() if t["kind"] == "table" and t["rows"]}
    found = []
    for name, cells in step.get("picks", {}).items():
        if name in tables and len(cells) == 1:
            row, column = divmod(cells[0], len(tables[name]["columns"]))
            found += [r[column] for i, r in enumerate(tables[name]["rows"]) if i != row]
            found += tables[name]["rows"][row]
    if "idxmax" in ast.unparse(node):          # the winner is a label
        found += [label for t in tables.values() for label in t["index"] if len(t["shape"]) == 1]
    quoted = answer[:1] in "'\""
    return [(repr(text) if quoted else text, "mixed-up") for text in dict.fromkeys(found)
            if quoted == (as_number(text) is None)]


# Nobody can work these out in their head. Ask only if the answer is a clean 0 or 1.
TOO_HARD = re.compile(r"train_test_split|polyfit|polyval|_test\b|round\(bias|round\(weight"
                      r"|cross_val_score|components_|explained_variance|\.std\(axis=0|transform\(|predict\(x\[|\.mean_\b"
                      r"|new_guess =|new_loss =|torch\.(sigmoid|softmax|tanh)|line_mark =|tree_mark =|final =|best\.predict")
CLEAN = ("0.0", "1.0", "0", "1", "True", "False")


def too_hard(source, answer):
    """Is this more than a person can work out in their head?"""
    if re.match(r"slope_[wb] =", source):       # -10.0 is fine, but -22.6667 is not
        return len(answer.partition(".")[2]) > 1
    if re.match(r"to_[ab] =", source):          # the same for lists of distances
        return bool(re.search(r"\.\d\d", answer))
    return bool(TOO_HARD.search(source)) and answer not in CLEAN


def plain_zero(text):
    """Python has a -0.0, but it's the same number as 0.0."""
    return re.sub(r"-0\.0(?!\d)", "0.0", text)


def slip_numbers(node, step):
    """One number came out of a sum, so offer the results of small mistakes."""
    whole = lambda v: isinstance(v, float) and v == int(v)
    return [(repr(int(v)) if whole(v) else repr(round(v, 4)), "wrong-math")
            for v in slips.slips(node, step) if not isinstance(v, list)]


def same_kind(answer, wrong):
    """If the answer is 6.0, a wrong answer of 5 should say 5.0."""
    if as_number(answer) is None:
        return []
    return [(repr(float(text)) if "." in answer else text, why) for text, why in wrong]


def slip_arrays(node, step, array):
    """The same for arrays. A wrong answer has the same shape as the right one."""
    dots, found = any("." in c for c in array["cells"] or []), []
    for value in slips.slips(node, step):
        cells = slips.flat(value)
        if isinstance(value, list) and len(cells) == array["size"]:
            texts = [repr(round(c, 4)) if dots or c != int(c) else repr(int(c)) for c in cells]
            found.append((show_array({**array, "cells": texts}), "wrong-math"))
    return found


def make_choices(answer, wrong, rng):
    """Mix the answer with up to three different wrong ones."""
    if "..." in answer:          # shortened on screen, so not fair to ask
        return None
    answer = plain_zero(answer)
    seen, choices = {answer}, [{"text": answer, "correct": True, "mistake": None}]
    for text, mistake in wrong:
        text = plain_zero(text)
        if text not in seen and "..." not in text and len(choices) < 4:
            seen.add(text)
            choices.append({"text": text, "correct": False, "mistake": mistake})
    if len(choices) < 3 and answer not in ("True", "False"):
        return None
    rng.shuffle(choices)
    return choices


# ---------- the questions ----------

def make_questions(code, recording, rng=random):
    """Every fair question we can ask about this recording."""
    code_map, steps, found = CodeMap(code), recording["steps"], []

    def add(kind, i, reveal, prompt, answer, wrong, base, skill):
        choices = make_choices(answer, wrong, rng)
        if choices:
            line = steps[i]["line"]
            found.append({
                "kind": kind, "step": i, "reveal": reveal, "line": line,
                "prompt": prompt, "choices": choices, "skill": skill,
                "difficulty": difficulty_for(code_map, line, base, skill,
                                             len(steps[i]["frames"]))})

    def ask_about_object(i, j, name, now, step, after):
        """An object is too big for one answer, so ask about its first part."""
        old, thing = step["frames"][-1]["vars"].get(name), look_up(now, after["heap"])
        if (old and old.get("ref") == now["ref"]) or not thing["items"]:
            return
        key, first = thing["items"][0]
        if "text" not in first:
            return
        wrong = []
        if old and is_object(old, step["heap"]):
            wrong.append((show(look_up(old, step["heap"])["items"][0][1], step["heap"]), "stale"))
        wrong += [(show(t["items"][0][1], after["heap"]), "wrong-arrow")
                  for t in after["heap"].values() if t["type"] == thing["type"]]
        add("value", i, j, f"After this line runs, what will {name}.{key} be?",
            first["text"], wrong, 25, skill_for(code_map, step["line"]))

    def ask_about_array(i, j, name, node, step, after):
        array = look_up(after["frames"][-1]["vars"][name], after["heap"])
        arrays = [look_up(v, step["heap"]) for v in step["frames"][-1]["vars"].values() if "ref" in v]
        shapes = [a for a in arrays if a["kind"] == "array"]
        skill = skill_for(code_map, step["line"])
        if name not in step["frames"][-1]["vars"] and array["shape"] not in [a["shape"] for a in shapes]:
            add("shape", i, j, f"What shape will {name} have?", show_shape(array),
                wrong_shapes(array, shapes), 22, skill)
        # Values typed into the line, or picked at random, are not real questions.
        source = ast.unparse(node)
        typed = re.fullmatch(r"\w+ = (np\.array|torch\.tensor)\([\[\]\d., \-]*(, (dtype|requires_grad)=[\w.]+)*\)", source)
        if not typed and "rng" not in source and array["size"] and not too_hard(source, show_array(array)):
            add("value", i, j, f"After this line runs, what will {name} be?", show_array(array),
                slip_arrays(node, step, array) + wrong_arrays(node, name, step, after), 26, skill)

    def ask_about_table(i, j, name, node, step, after):
        table = look_up(after["frames"][-1]["vars"][name], after["heap"])
        old = look_up(step["frames"][-1]["vars"].get(name, {}), step["heap"])
        skill = skill_for(code_map, step["line"])
        if table["rows"] is None:
            return
        if old and old["kind"] == "table" and old["index"] == table["index"] and len(table["shape"]) == 2:
            # The same table with one new or changed column: ask only about that.
            for c, column in enumerate(table["columns"]):
                was = [r[old["columns"].index(column)] for r in old["rows"]] if column in old["columns"] else None
                now = [r[c] for r in table["rows"]]
                if now == was:
                    continue
                line = lambda cells: "[" + ", ".join(cells) + "]"
                wrong = [(line(was), "stale")] if was else []
                wrong += [(line([r[k] for r in old["rows"]]), "mixed-up") for k in range(len(old["columns"]))]
                flip = {"True": "False", "False": "True"}
                wrong = [(line([flip[v] for v in now]), "flipped")] + wrong if set(now) <= set(flip) else wrong
                wrong += [(line(now[::-1]), "wrong-order"), (line(now[1:] + now[:1]), "wrong-order")]
                add("value", i, j, f"What will the column '{column}' hold after this line?", line(now), wrong, 26, skill)
                return
        others = [t for v in step["frames"][-1]["vars"].values() if "ref" in v
                  for t in [look_up(v, step["heap"])] if t["kind"] == "table"]
        if len(table["shape"]) == 2 and table["shape"] not in [t["shape"] for t in others]:
            rows, columns = table["shape"]
            near = [[columns, rows], [rows + 1, columns], [rows, columns + 1], [rows, columns - 1]]
            wrong = [(show_shape(t), "mixed-up") for t in others] + [(show_shape({"shape": s}), "wrong-shape") for s in near]
            add("shape", i, j, f"What shape will {name} have? (rows, columns)", show_shape(table), wrong, 22, skill)
        typed = isinstance(node, ast.Assign) and ast.unparse(node.value).startswith("pd.DataFrame({")
        if not typed and table["size"]:
            add("value", i, j, f"After this line runs, what will {name} be?", show_table(table),
                wrong_tables(node, name, step, after), 28, skill)

    for i, step in enumerate(steps):
        node = code_map.statement.get(step["line"])
        if step["event"] != "line" or node is None:
            continue
        j = next_in_same_function(steps, i)
        if j is None or isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            continue
        if any(s.get("failed") for s in steps[i:j + 1]):
            continue
        after = steps[j]
        if isinstance(node, (ast.If, ast.For, ast.While)) and after["event"] == "line":
            options = [node.body[0].lineno]
            if node.orelse:
                options.append(node.orelse[0].lineno)
            if step["line"] in code_map.after:
                options.append(code_map.after[step["line"]])
            options += sorted((n for n in code_map.statement if n != after["line"]),
                              key=lambda n: abs(n - step["line"]))
            label = lambda n: f"Line {n}: {code_map.text(n)}"
            add("line", i, j, "Which line runs next?", label(after["line"]),
                [(label(n), "wrong-branch") for n in options], 20,
                skill_for(code_map, step["line"]))
        if isinstance(node, ast.Return) and after["event"] == "return":
            answer = show(after["returned"], after["heap"])
            add("return", i, j, "What will this function return?", answer,
                wrong_values(answer, None, list(variables(step).values())), 22,
                skill_for(code_map, step["line"]))
            continue
        if isinstance(node, BLOCKS) and not isinstance(node, ast.For):
            continue
        old, new = variables(step), variables(after)
        changed = [n for n in new if new[n] != old.get(n)]
        source = ast.unparse(node)
        simple = isinstance(node, ast.Assign) and not any(
            isinstance(n, (ast.Name, ast.Call, ast.BinOp)) for n in ast.walk(node.value)) or bool(
            re.fullmatch(r"\w+ = torch\.tensor\(-?[\d.]+(, requires_grad=True)?\)", source))
        for name in changed[:2]:
            if simple:
                break           # "x = 5, what is x?" is not a real question
            now, heap = after["frames"][-1]["vars"][name], after["heap"]
            if now.get("type") in ("chart", "model"):
                continue        # the questions below ask about the chart itself
            if is_object(now, heap):
                ask_about_object(i, j, name, now, step, after)
                continue
            if "(" in new[name] and any(t["kind"] == "object" for t in heap.values()):
                continue        # a list full of objects is too long to ask about
            if look_up(now, heap) and look_up(now, heap)["kind"] == "array":
                ask_about_array(i, j, name, node, step, after)
                continue
            if look_up(now, heap) and look_up(now, heap)["kind"] == "table":
                ask_about_table(i, j, name, node, step, after)
                continue
            if too_hard(source, new[name]):
                continue
            uphill = []
            if name in slopes(step) and name in old:        # it took a step, so offer the other way
                uphill = [(repr(round(2 * float(old[name]) - float(new[name]), 4)), "uphill")]
            others = [v for n, v in old.items() if n != name and "\n" not in v]
            # Other items from the lists make believable wrong answers too.
            others += [item["text"] for thing in step["heap"].values()
                       if thing["kind"] == "list" for _, item in thing["items"]
                       if item.get("type") == "str"]
            add("value", i, j, f"After this line runs, what will {name} be?",
                new[name], uphill + neighbours(node, step, new[name]) + same_kind(
                    new[name], slip_numbers(node, step)) + wrong_values(new[name], old.get(name), others), 15,
                skill_for(code_map, step["line"], new[name]))
        was = slopes(step)
        for name, slope in slopes(after).items():
            if name in was and was[name] != slope and fair_slope(slope):
                add("value", i, j, f"After this line runs, what will {name}.grad be?", slope,
                    wrong_slopes(name, slope, was), 24, skill_for(code_map, step["line"]))
        for prompt, right, wrong, hard in chart_questions.questions(step, after, source):
            add("chart", i, j, prompt, right, wrong, hard, skill_for(code_map, step["line"]))
        printed = after["output"][len(step["output"]):]
        if printed.strip() and "print" in code_map.calls(node):
            answer = printed.strip("\n")
            wrong = [(v.strip("'\""), "mixed-up") for v in old.values()]
            if as_number(answer) is not None:
                wrong = wrong_values(answer, None, []) + wrong
            sizes = re.fullmatch(r"\((\d+(?:, \d+)*),?\)", answer)
            if sizes:                   # it printed a shape
                shape = [int(n) for n in sizes[1].split(", ")]
                size = 1
                for n in shape:
                    size *= n
                wrong = wrong_shapes({"shape": shape, "size": size}, []) + wrong
            parts = answer.split(" ")
            if len(parts) > 1 and all(as_number(p) is not None for p in parts):
                first, *rest = parts            # it printed several numbers
                wrong = [(" ".join(parts[::-1]), "wrong-order"), (" ".join([first] * len(parts)), "mixed-up"),
                         (" ".join([rest[-1]] * len(parts)), "mixed-up")]
            if "\n" not in answer:
                wrong = [w for w in wrong if "\n" not in w[0]]
            wrong = [(text, why) for text, why in wrong if "random" not in text]
            if answer in ("True", "False"):
                wrong = [("False" if answer == "True" else "True", "flipped")]
            add("output", i, j, "What will this line print?", answer, wrong, 18,
                skill_for(code_map, step["line"]))
    return found


# ---------- the storyteller ----------

def tell_story(code, recording):
    """One plain sentence per step: what just changed, and what comes next."""
    code_map, steps, stories = CodeMap(code), recording["steps"], []
    for i, step in enumerate(steps):
        now = step["frames"][-1]
        changed = ""
        if step["event"] == "call":
            if len(step["frames"]) == 1:
                stories.append({"changed": "The program starts with no variables.", "next": ""})
                continue
            given = ", ".join(f"{k} = {v}" for k, v in facts(step).items() if "." not in k)
            changed = f"{now['name']} was called" + (f" with {given}." if given else ".")
        else:
            for j in range(i - 1, -1, -1):
                if steps[j]["frames"][-1]["id"] == now["id"]:
                    changed = news(facts(steps[j]), facts(step))
                    if not changed:       # the same size, but other cells inside
                        old, new = variables(steps[j]), variables(step)
                        changed = " ".join(f"Some cells in {n} changed." for n in new
                                           if n in old and old[n] != new[n])
                    drawn = chart_questions.news(steps[j], step)
                    changed = " ".join(filter(None, [changed, drawn]))
                    break
        node = code_map.statement.get(step["line"])
        if step["event"] == "return":
            coming = ("The program is finished." if len(step["frames"]) == 1 else
                      f"{now['name']} hands back {brief(step['returned'], step['heap'])}.")
        elif step["event"] == "call":
            coming = ""
        elif isinstance(node, ast.While):
            coming = "Next: check whether the loop should go round again."
        elif isinstance(node, ast.For):
            coming = "Next: take the next item, or leave the loop if none are left."
        elif isinstance(node, ast.If):
            coming = "Next: check this condition and pick a path."
        else:
            coming = f"Next: run line {step['line']}."
        stories.append({"changed": changed, "next": coming})
    return stories
