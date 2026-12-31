"""THE ARRAY WATCHER: helps the recorder understand NumPy arrays.

It runs inside the locked box, together with recorder.py. It answers:
  - what does this array look like?              (picture_of)
  - which cells is the next line about to use?   (touched)

The trick for the second one: make a second array of the same shape that holds
the numbers 0, 1, 2, ... and do the same slicing to it. The numbers that come
out are the cells that were picked.
"""
import ast
import copy
import sys

MAX_CELLS = 150
MOVES = {"reshape", "ravel", "flatten", "transpose", "copy"}   # only move cells around
ADD_UP = {"sum", "mean", "max", "min", "argmax", "argmin"}     # work along an axis


def numpy():
    """NumPy, but only if the player's code has imported it."""
    return sys.modules.get("numpy")


def is_array(obj):
    np = numpy()
    return np is not None and hasattr(np, "ndarray") and isinstance(obj, np.ndarray)


def has_cells(obj):
    """An array, or a PyTorch tensor. Both are cut and stretched in the same way."""
    lib = sys.modules.get("torch")
    return is_array(obj) or lib is not None and hasattr(lib, "Tensor") and isinstance(obj, lib.Tensor)


def is_number(obj):
    """NumPy has its own number types, such as int64."""
    np = numpy()
    return np is not None and hasattr(np, "generic") and isinstance(obj, np.generic)


def text(value):
    """One cell as short text. Long decimals are rounded, and -0.0 becomes 0.0."""
    value = value.item() if hasattr(value, "item") else value
    return repr(round(value, 4) + 0.0) if isinstance(value, float) else repr(value)


def picture_of(array):
    """Plain data that the browser can draw."""
    small = array.size <= MAX_CELLS and array.ndim <= 2
    return {"type": "ndarray", "kind": "array", "items": [], "size": array.size,
            "shape": list(array.shape), "dtype": str(array.dtype),
            "cells": [text(x) for x in array.ravel()] if small else None}


def statements(code):
    """{line: statement}, using only the first line of a block."""
    found = {}
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.stmt):
            found.setdefault(node.lineno, node)
    return found


def chain_start(node):
    """For a[1:].T this gives the name 'a'. None if it isn't such a chain."""
    while True:
        if isinstance(node, ast.Name):
            return node
        if isinstance(node, ast.Subscript) or isinstance(node, ast.Attribute) and node.attr == "T":
            if isinstance(node, ast.Subscript) and any(isinstance(n, ast.Call) for n in ast.walk(node.slice)):
                return None               # never run the player's functions twice
            node = node.value
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and node.func.attr in MOVES
              and not any(isinstance(n, ast.Call) for a in node.args for n in ast.walk(a))):
            node = node.func.value
        else:
            return None


def value_of(node, names):
    node = copy.deepcopy(node)
    for part in ast.walk(node):
        if hasattr(part, "ctx"):
            part.ctx = ast.Load()
    return eval(compile(ast.Expression(node), "<looking>", "eval"), names)


def touched(statement, names):
    """What the next line does to arrays: {"picks", "stretch", "axis"}."""
    np, found = numpy(), {}
    if np is None or not hasattr(np, "ndarray") or isinstance(
            statement, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
        return found
    # For a block such as 'if', look only at its first line.
    parts = [p for p in (getattr(statement, "test", None), getattr(statement, "iter", None)) if p]
    todo = parts if parts and hasattr(statement, "body") else [statement]
    while todo:
        node = todo.pop()
        start = chain_start(node) if not isinstance(node, (ast.stmt, ast.Name)) else None
        if start is not None and has_cells(names.get(start.id)) and np.prod(names[start.id].shape) <= MAX_CELLS:
            array = names[start.id]
            numbered = copy.deepcopy(node)
            chain_start(numbered).id = "__cells__"
            try:
                cells = value_of(numbered, {**names, "__cells__": np.arange(int(np.prod(array.shape))).reshape(tuple(array.shape))})
                found.setdefault("picks", {})[start.id] = [int(c) for c in np.ravel(cells)]
            except Exception:
                pass                      # the real line will show the error
            continue
        if isinstance(node, (ast.BinOp, ast.Compare)) and not isinstance(getattr(node, "op", None), ast.MatMult):
            sides = [node.left, node.right] if isinstance(node, ast.BinOp) else [node.left, *node.comparators]
            named = [s.id for s in sides if isinstance(s, ast.Name) and has_cells(names.get(s.id))]
            if len(named) == 2:
                try:
                    shape = np.broadcast_shapes(*[names[n].shape for n in named])
                    for n in named:
                        if names[n].shape != shape and len(shape) <= 2:
                            found.setdefault("stretch", {})[n] = list(shape)
                except ValueError:
                    pass
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ADD_UP:
            owner = node.func.value
            axis = next((k.value.value for k in node.keywords
                         if k.arg in ("axis", "dim") and isinstance(k.value, ast.Constant)), None)
            if isinstance(owner, ast.Name) and has_cells(names.get(owner.id)) and axis in (0, 1):
                found["axis"] = {"name": owner.id, "axis": axis}
        todo += list(ast.iter_child_nodes(node))
    return found


# ---------- checking answers ----------

def as_input(value):
    """Level tests are written as plain lists. Turn them into arrays."""
    return numpy().array(value) if isinstance(value, list) else value


def shown(value):
    if is_array(value):
        return numpy().array2string(value, separator=", ", precision=4, threshold=200)
    return text(value) if is_number(value) else repr(value)


def compare(got, want):
    """One row of the results table. Tiny rounding differences are fine."""
    np, wanted = numpy(), as_input(want)
    row = {"expected": shown(wanted), "got": shown(got)[:300], "ok": False}
    if isinstance(want, list):
        row["shapes"] = [str(np.shape(got)) if is_array(got) else None, str(wanted.shape)]
        if not is_array(got) or got.shape != wanted.shape:
            return row
    a, b = np.asarray(got), np.asarray(wanted)
    if a.dtype == object or a.shape != b.shape or (a.dtype == bool) != (b.dtype == bool):
        return row
    if "U" in (a.dtype.kind, b.dtype.kind):          # words must be exactly the same
        row["ok"] = a.dtype.kind == b.dtype.kind and bool((a == b).all())
        return row
    row["ok"] = bool(np.allclose(a, b))
    return row
