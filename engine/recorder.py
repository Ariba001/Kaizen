"""THE RECORDER: runs a piece of Python and takes a snapshot before every line.

It is started as a separate program by sandbox.py. It reads a job from stdin
and prints one JSON answer. There are two kinds of job:

  {"mode": "record", "code": "..."}              -> every step the code took
  {"mode": "check", "code": "...", "function": "f", "tests": [...]}
                                                 -> which tests passed
"""
import copy
import io
import json
import os
import sys
import types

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
        number = self.number(obj)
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
    steps, snap, output = [], Snapshotter(), io.StringIO()
    error = None
    stopped = False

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
    return {"steps": steps, "error": error, "stopped": stopped,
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


def check(code, function, tests):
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
            got = space[function](*copy.deepcopy(test["args"]))
            row.update(ok=bool(same(got, test["expect"])), got=short(got))
        except BaseException as e:
            row.update(ok=False, got=None, error=describe_error(e))
        results.append(row)
    return {"error": None, "results": results}


if __name__ == "__main__":
    job = json.loads(sys.stdin.read())
    # Keep a private copy of the real output, so only we can write the answer.
    answer_pipe = os.fdopen(os.dup(1), "w")
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
    if job["mode"] == "record":
        answer = record(job["code"], job.get("skip", ()))
    else:
        answer = check(job["code"], job["function"], job["tests"])
    answer_pipe.write(json.dumps(answer))
    answer_pipe.flush()
    os._exit(0)
