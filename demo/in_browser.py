"""Runs the real engine inside the browser, with Pyodide (Python for browsers).

The page itself is the locked box here: this code can't reach the visitor's
files. So we only swap sandbox.py for a version that runs the recorder directly.
"""
import ast
import json
import sys
import types

sys.path.insert(0, "/kaizen")
import engine
from engine import recorder

sandbox = types.ModuleType("engine.sandbox")


def get_ready(code):
    if "matplotlib" in code:
        recorder.charts.get_ready("")
    try:
        recorder.models.load_first(ast.parse(code))
    except (SyntaxError, ValueError):
        pass


def record(code, skip=()):
    get_ready(code)
    return json.loads(json.dumps(recorder.record(code, skip)))


def check(code, function, tests, data=None):
    get_ready(code + ("matplotlib" if data == "charts" else ""))
    return json.loads(json.dumps(recorder.check(code, function, tests, data)))


sandbox.box, sandbox.LIBS, sandbox.record, sandbox.check = (lambda: []), None, record, check
sys.modules["engine.sandbox"] = engine.sandbox = sandbox
import server


def answer(job):
    """The same actions as server.py. The page keeps the score itself."""
    job = json.loads(job)
    brain = server.Brain(":memory:")
    try:
        return json.dumps(server.ACTIONS[job["action"]](brain, job["ask"]))
    except server.BadRequest as problem:
        return json.dumps({"problem": str(problem)})
    finally:
        brain.close()
