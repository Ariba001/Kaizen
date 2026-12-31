"""THE RECORDER: runs a piece of Python and takes a snapshot before every line.

It is started as a separate program by sandbox.py. It reads a job from stdin
and prints one JSON answer. There are two kinds of job:

  {"mode": "record", "code": "..."}              -> every step the code took
  {"mode": "check", "code": "...", "function": "f", "tests": [...]}
                                                 -> which tests passed
"""
import ast
import copy
import io
import json
import os
import sys
import types

# Python starts this file on its own, so tell it where these five are.
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arrays
import charts
import models
import tables
import tensors
sys.path.remove(HERE)

MAX_STEPS = 600      # stop recording here, so endless loops still give a result
MAX_ITEMS = 40       # show at most this many items of a list
MAX_OUTPUT = 5000    # characters of print() output we keep
FILENAME = "<your code>"
HIDDEN = (types.ModuleType, types.FunctionType, types.BuiltinFunctionType, type)


class TooManySteps(BaseException):
    """Raised on purpose to stop code that runs for too long."""


def short(value):
    """Turn a simple value into text, cutting it if it is huge."""
    try:
        text = repr(value)
    except ValueError:          # Python refuses to print gigantic numbers
        text = "<huge number>"
    return text if len(text) <= 80 else text[:77] + "..."


class Snapshotter:
    """Turns live Python objects into plain data the browser can draw."""

    def __init__(self):
        self.numbers = {}    # id(object) -> small friendly number
        self.keep = []       # keep objects alive so Python can't reuse their id

    def number(self, obj):
        if id(obj) not in self.numbers:
            self.numbers[id(obj)] = len(self.numbers) + 1
            self.keep.append(obj)
        return self.numbers[id(obj)]

    def value(self, obj, heap):
        """Simple values are stored directly. Lists, dicts and objects live in
        the 'heap', and we store only a reference (an arrow) to them."""
        if obj is None or type(obj) in (int, float, bool, str, complex, bytes):
            return {"type": type(obj).__name__, "text": short(obj)}
        if isinstance(obj, HIDDEN):
            return {"type": "function", "text": getattr(obj, "__name__", "?")}
        if charts.name_of(obj):
            return {"type": "chart", "text": charts.name_of(obj)}
        if models.is_model(obj):
            return {"type": "model", "text": models.name_of(obj)}
        if tensors.is_tool(obj):
            return {"type": "model", "text": tensors.name_of(obj)}
        if tensors.is_tensor(obj) and obj.ndim == 0:
            return tensors.picture_of(obj)
        if arrays.is_number(obj):
            kind = type(obj.item()).__name__
            return {"type": kind, "text": arrays.text(obj)}
        if type(obj).__module__.startswith("numpy.random"):
            return {"type": "function", "text": "random numbers"}
        if type(obj).__module__.startswith("pandas"):
            if type(obj).__name__.endswith("GroupBy"):
                return {"type": "function", "text": "groups"}
            if type(obj).__name__ in ("Timestamp", "NaTType", "NAType"):
                return {"type": "date", "text": tables.text(obj)}
        number = self.number(obj)
        if tables.is_table(obj):
            heap[number] = tables.picture_of(obj)
        if arrays.is_array(obj):
            heap[number] = arrays.picture_of(obj)
        if tensors.is_tensor(obj):
            heap[number] = tensors.picture_of(obj)
        if number not in heap:
            entry = heap[number] = {"type": type(obj).__name__, "items": []}
            if isinstance(obj, dict):
                pairs = list(obj.items())
            elif isinstance(obj, (list, tuple, set, frozenset)):
                pairs = list(enumerate(obj))
            else:
                pairs = list(getattr(obj, "__dict__", {}).items())
            entry["kind"] = (
                "dict" if isinstance(obj, dict)
                else "set" if isinstance(obj, (set, frozenset))
                else "list" if isinstance(obj, (list, tuple))
                else "object")
            entry["size"] = len(pairs)
            for key, item in pairs[:MAX_ITEMS]:
                label = short(key) if entry["kind"] == "dict" else str(key)
                entry["items"].append([label, self.value(item, heap)])
        return {"ref": number}


def record(code, skip=()):
    """`skip` names functions to run without showing their steps."""
    steps, snap, output, camera = [], Snapshotter(), io.StringIO(), charts.Camera()
    error = None
    stopped = False
    try:
        statements = arrays.statements(code)
    except SyntaxError:
        statements = {}           # compile() below reports it properly

    def take_snapshot(frame, event, arg):
        heap, frames = {}, []
        f = frame
        while f is not None:
            if f.f_code.co_filename == FILENAME:
                names = {}
                for name, val in list(f.f_locals.items()):
                    if name.startswith("__") or isinstance(val, HIDDEN):
                        continue
                    names[name] = snap.value(val, heap)
                frames.append({
                    "id": snap.number(f),
                    "name": f.f_code.co_name.replace("<module>", "main program"),
                    "line": f.f_lineno,
                    "vars": names,
                })
            f = f.f_back
        frames.reverse()      # oldest first, the running function last
        step = {"event": event, "line": frame.f_lineno, "frames": frames,
                "output": output.getvalue()[:MAX_OUTPUT]}
        if event == "return":
            step["returned"] = snap.value(arg, heap)
        step["heap"] = heap
        said = models.curves(frame.f_locals)
        if said:
            step["models"] = said
        view = camera.look(final=event == "return" and len(frames) == 1)
        if view:
            step["chart"] = view
        if event == "line" and frame.f_lineno in statements:
            names = {**frame.f_globals, **frame.f_locals}
            step.update(arrays.touched(statements[frame.f_lineno], names))
            step.update(tables.touched(statements[frame.f_lineno], names))
        steps.append(step)

    def watcher(frame, event, arg):
        """Python calls this for us: before each line, call, return, or error."""
        if frame.f_code.co_filename != FILENAME:
            return None       # not the player's code, so ignore it
        name, inside_function = frame.f_code.co_name, frame.f_code.co_flags & 1
        if name in skip or (not inside_function and name != "<module>"):
            return None       # setting up a class is not worth watching
        if len(steps) >= MAX_STEPS:
            raise TooManySteps
        if event in ("call", "line", "return"):
            take_snapshot(frame, event, arg)
        elif event == "exception" and steps:
            steps[-1]["failed"] = True    # so no question is asked about it
        return watcher

    real_out, sys.stdout = sys.stdout, output
    try:
        program = compile(code, FILENAME, "exec")
        sys.settrace(watcher)
        exec(program, {"__name__": "__main__"})
    except TooManySteps:
        stopped = True
    except BaseException as e:
        error = describe_error(e)
    finally:
        sys.settrace(None)
        sys.stdout = real_out
    return {"steps": steps, "error": error, "stopped": stopped, "images": camera.images,
            "output": output.getvalue()[:MAX_OUTPUT]}


def describe_error(e):
    line = getattr(e, "lineno", None) if isinstance(e, SyntaxError) else None
    tb = e.__traceback__
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == FILENAME:
            line = tb.tb_lineno
        tb = tb.tb_next
    message = e.msg if isinstance(e, SyntaxError) else str(e)
    return {"type": type(e).__name__, "message": message, "line": line}


def same(a, b):
    """1 == True in Python, but a test should not accept one for the other."""
    return a == b and isinstance(a, bool) == isinstance(b, bool)


def check(code, function, tests, data=None):
    """`data` says which kind of thing the tests hold: "arrays", "tensors", "tables", "charts" or None."""
    helper = {"arrays": arrays, "tensors": tensors, "tables": tables}.get(data)
    results = []
    sys.stdout = io.StringIO()
    try:
        space = {"__name__": "__main__"}
        exec(compile(code, FILENAME, "exec"), space)
        if not callable(space.get(function)):
            return {"error": {"type": "MissingFunction", "line": None,
                              "message": f"There is no function called {function}."},
                    "results": []}
    except BaseException as e:
        return {"error": describe_error(e), "results": []}
    for test in tests:
        row = {"args": [short(a) for a in test["args"]],
               "expected": short(test["expect"])}
        try:
            given = copy.deepcopy(test["args"])
            if data == "charts":
                if charts.pyplot():
                    charts.pyplot().close("all")
                row.update(charts.compare(space[function](*given), test["expect"]))
            elif helper:
                given = [helper.as_input(a) for a in given]
                row["args"] = [helper.shown(a) for a in given]
                row.update(helper.compare(space[function](*given), test["expect"]))
            else:
                got = space[function](*given)
                row.update(ok=bool(same(got, test["expect"])), got=short(got))
        except BaseException as e:
            row.update(ok=False, got=None, error=describe_error(e))
        results.append(row)
    return {"error": None, "results": results}


if __name__ == "__main__":
    job = json.loads(sys.stdin.read())
    if job["libs"]:
        sys.path.append(job["libs"])          # NumPy and friends
        os.environ.update(OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2")
        # Load these now, because loading them while we watch would be slow.
        if job.get("data") or "numpy" in job["code"] or "pandas" in job["code"]:
            import numpy
        if job.get("data") == "tables" or "pandas" in job["code"]:
            import pandas
        try:
            models.load_first(ast.parse(job["code"]))
            if "torch.optim" in job["code"]:
                import torch._dynamo      # the first optimiser needs this, and it's big
        except (SyntaxError, ValueError, ImportError):
            pass                  # compile() reports it properly later
        if job.get("data") == "charts" or "matplotlib" in job["code"]:
            charts.get_ready(job["libs"])
    # Keep a private copy of the real output, so only we can write the answer.
    answer_pipe = os.fdopen(os.dup(1), "w")
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
    if job["mode"] == "record":
        answer = record(job["code"], job.get("skip", ()))
    else:
        answer = check(job["code"], job["function"], job["tests"], job.get("data"))
    answer_pipe.write(json.dumps(answer))
    answer_pipe.flush()
    os._exit(0)
