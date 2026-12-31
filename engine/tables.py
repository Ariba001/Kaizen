"""THE TABLE WATCHER: helps the recorder understand pandas tables.

It is arrays.py's twin, and runs inside the locked box too. It answers:
  - what does this table look like?            (picture_of)
  - which rows is the next line about to use?  (touched)

touched() can report "picks" (cells that are chosen), "groups" (which group each
row belongs to) and "match" (which rows of two tables belong together).
"""
import ast
import copy
import datetime
import sys

import arrays

MAX_ROWS, MAX_COLUMNS = 12, 8
PICK = {"head", "tail", "sort_values", "sort_index", "dropna", "drop_duplicates", "nlargest"}
# Methods that only look, so it is safe to run them one extra time.
SAFE = PICK | {"isna", "notna", "isin", "between", "mean", "max", "min", "sum"}


def pandas():
    """pandas, but only once it is completely loaded."""
    pd = sys.modules.get("pandas")
    return pd if hasattr(pd, "DataFrame") and hasattr(pd, "Series") else None


def is_table(obj):
    pd = pandas()
    return pd is not None and isinstance(obj, (pd.DataFrame, pd.Series))


def text(value):
    """One cell as short text."""
    pd = pandas()
    if value is None or value is pd.NA or value is pd.NaT or value != value:
        return "NaN"
    if isinstance(value, (datetime.date, datetime.datetime)):
        return str(value)[:10]
    return value if isinstance(value, str) else arrays.text(value)


def as_frame(table):
    """A Series is drawn as a table with one column."""
    return table if isinstance(table, pandas().DataFrame) else table.to_frame(
        name=table.name if table.name is not None else "value")


def picture_of(table):
    frame = as_frame(table)
    small = len(frame) <= MAX_ROWS and len(frame.columns) <= MAX_COLUMNS
    return {"type": type(table).__name__, "kind": "table", "items": [], "size": frame.size,
            "shape": list(table.shape),
            "columns": [text(c) for c in frame.columns],
            "index": [text(i) for i in frame.index] if small else [],
            "rows": [[text(x) for x in row] for row in frame.itertuples(index=False, name=None)]
                    if small else None}


# ---------- what the next line does ----------

def chain(node):
    """For homes[...].head(2) this gives (the name 'homes', the methods used)."""
    methods = set()
    while not isinstance(node, ast.Name):
        if isinstance(node, ast.Subscript):
            inside = [node.slice]
            node = node.value
        elif isinstance(node, ast.Attribute) and node.attr in ("loc", "iloc"):
            inside, node = [], node.value
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in PICK:
            methods.add(node.func.attr)
            inside, node = node.args, node.func.value
        else:
            return None, methods
        for call in (n for part in inside for n in ast.walk(part) if isinstance(n, ast.Call)):
            if not isinstance(call.func, ast.Attribute) or call.func.attr not in SAFE:
                return None, methods          # never run the player's functions twice
    return node, methods


def picked_cells(node, start, methods, names):
    """Cell numbers, counted row by row. Uses the same trick as arrays.py."""
    pd, np, table = pandas(), arrays.numpy(), names[start.id]
    frame = as_frame(table)
    if methods:                               # sorting needs the real values
        result = arrays.value_of(node, names)
        rows = frame.index.get_indexer(result.index)
        columns = range(len(frame.columns))
        if isinstance(result, pd.DataFrame):
            columns = frame.columns.get_indexer(result.columns)
        elif isinstance(table, pd.DataFrame):
            columns = [list(frame.columns).index(result.name)]
        return [int(r) * len(frame.columns) + int(c) for r in rows for c in columns]
    numbers = np.arange(frame.size).reshape(frame.shape)
    numbered = (pd.DataFrame(numbers, index=table.index, columns=table.columns)
                if isinstance(table, pd.DataFrame) else pd.Series(numbers[:, 0], index=table.index))
    node = copy.deepcopy(node)
    chain(node)[0].id = "__cells__"
    return [int(c) for c in np.ravel(arrays.value_of(node, {**names, "__cells__": numbered}))]


def constant(call, name, place=None):
    """The text given to an option such as on='id', or to the first argument."""
    found = [k.value for k in call.keywords if k.arg == name]
    if not found and place is not None and len(call.args) > place:
        found = [call.args[place]]
    return found[0].value if found and isinstance(found[0], ast.Constant) else None


def matching(left_name, right_name, call, names):
    left, right, key = names[left_name], names[right_name], constant(call, "on")
    pairs, order = [], []
    for i, value in enumerate(left[key]):
        partners = [j for j, other in enumerate(right[key]) if other == value]
        pairs += [[i, j] for j in partners]
        order += [i] * len(partners) or ([i] if constant(call, "how") == "left" else [])
    return {"left": left_name, "right": right_name, "pairs": pairs, "from": order}


def touched(statement, names):
    found, todo = {}, [statement]
    if pandas() is None or not isinstance(statement, (ast.Assign, ast.AugAssign, ast.Expr, ast.Return)):
        return found

    def usable(name):
        table = names.get(name)
        return is_table(table) and len(table) <= MAX_ROWS and table.index.is_unique

    while todo:
        node = todo.pop(0)
        try:
            if isinstance(node, (ast.Subscript, ast.Call)):
                start, methods = chain(node)
                if start is not None and usable(start.id):
                    cells = picked_cells(node, start, methods, names)
                    found.setdefault("picks", {}).setdefault(start.id, []).extend(cells)
                    continue
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                owner, method = node.func.value, node.func.attr
                if isinstance(owner, ast.Name) and usable(owner.id):
                    key = constant(node, "by", 0) if method == "groupby" else constant(node, "index")
                    if method in ("groupby", "pivot_table") and key:
                        codes = names[owner.id][key].astype("category").cat.codes
                        found["groups"] = {"name": owner.id, "codes": [int(c) for c in codes]}
                    if method == "merge" and node.args and isinstance(node.args[0], ast.Name):
                        found["match"] = matching(owner.id, node.args[0].id, node, names)
        except Exception:
            pass                              # the real line will show the error
        todo += list(ast.iter_child_nodes(node))
    return found


# ---------- checking answers ----------

def as_input(value):
    """Level tests write a table as {"column": [values]}."""
    return pandas().DataFrame(value) if isinstance(value, dict) else value


def shown(value):
    if is_table(value):
        return value.to_string()
    return arrays.text(value) if arrays.is_number(value) else repr(value)


def close(a, b):
    """Equal, or nearly equal decimals. Two missing values also match."""
    if text(a) == "NaN" or text(b) == "NaN":
        return text(a) == text(b)
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(float(a) - float(b)) < 1e-6


def compare(got, want):
    """`want` is a table, {"series": {label: value}}, or one plain value."""
    pd = pandas()
    if isinstance(want, dict) and "series" in want:
        wanted = pd.Series(want["series"])
        ok = isinstance(got, pd.Series) and {str(k) for k in got.index} == set(want["series"]) and all(
            close(v, want["series"][str(k)]) for k, v in got.items())
    elif isinstance(want, dict):
        wanted = pd.DataFrame(want)
        ok = (isinstance(got, pd.DataFrame) and list(got.columns) == list(wanted.columns)
              and len(got) == len(wanted)
              and all(close(a, b) for a, b in zip(got.to_numpy().ravel(), wanted.to_numpy().ravel())))
    else:
        wanted = want
        ok = got is not None and not is_table(got) and close(got, want)
    row = {"expected": shown(wanted), "got": shown(got)[:600], "ok": bool(ok)}
    if is_table(wanted):
        row["tables"] = [describe(got), describe(wanted)]
    return row


def describe(value):
    if not is_table(value):
        return None
    if value.ndim == 1:
        return f"a single column with {len(value)} values"
    return f"a table with {len(value)} row{'s' * (len(value) != 1)} and the columns {', '.join(map(str, value.columns))}"
