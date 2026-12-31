"""THE SERVER: start the game with  python3 server.py

It sends the web page to your browser and answers its questions. It only
listens on this computer, so nobody else on your network can reach it.
"""
import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from engine import hints, levels, questions, sandbox, shell, toolbox
from engine.brain import SKILLS, STAGES, STRUCTURES, Brain

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", 8000))
DATABASE = os.environ.get("GAME_DB", os.path.join(HERE, "progress.db"))
MAX_BODY = 100_000
PAGES = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/draw.js": ("draw.js", "text/javascript"),
    "/world.js": ("world.js", "text/javascript"),
    "/arrays.js": ("arrays.js", "text/javascript"),
    "/tables.js": ("tables.js", "text/javascript"),
    "/charts.js": ("charts.js", "text/javascript"),
    "/maths.js": ("maths.js", "text/javascript"),
    "/models.js": ("models.js", "text/javascript"),
    "/learners.js": ("learners.js", "text/javascript"),
    "/networks.js": ("networks.js", "text/javascript"),
    "/outline.js": ("outline.js", "text/javascript"),
    "/files.js": ("files.js", "text/javascript"),
    "/app.js": ("app.js", "text/javascript"),
}


class BadRequest(Exception):
    pass


# ---------- what the browser can ask for ----------

def home(brain, ask):
    all_levels = levels.all_levels()
    done = brain.finished()
    return {
        "xp": brain.xp(), "combo": brain.combo(), "stages": STAGES,
        "levels": [{"id": lv["id"], "title": lv["title"], "chapter": lv["chapter"],
                    "section": lv["section"], "skill": lv["skill"],
                    "ideas": [card["title"] for card in lv["lesson"]], "done": done.get(lv["id"], [])} for lv in all_levels],
        "skills": [{"name": s, "score": round(brain.skill(s)["score"]),
                    "seen": brain.skill(s)["due"] is not None} for s in SKILLS],
        "next": brain.recommend(all_levels),
        "habit": hints.MISTAKES.get(brain.habit()),
    }


def known_level(ask):
    """Only accept names of real level folders, never a made-up path."""
    if ask.get("level") not in [lv["id"] for lv in levels.all_levels()]:
        raise BadRequest("There is no such level.")
    return ask["level"]


def open_level(brain, ask):
    level = known_level(ask)
    info = levels.load(level)
    return {"id": level, "title": info["title"], "story": info["story"],
            "skill": info["skill"], "language": info["language"], "done": brain.finished().get(level, []),
            "lesson": info["lesson"], "parts": toolbox.parts(info),
            "fix": {"task": info["fix"]["task"], "clues": info["fix"]["clues"], "code": levels.read_code(info, "broken")},
            "write": {"task": info["write"]["task"], "clues": info["write"]["clues"], "code": levels.read_code(info, "write")}}


def what_to_run(ask):
    """Find the code, its files (Linux only) and what each line means."""
    if "level" not in ask:                      # the player's own code
        if not isinstance(ask.get("code"), str):
            raise BadRequest("No code was sent.")
        files = {"notes.txt": "milk\nbread\nmilk\n", "photos/cat.png": "a cat\n"}
        return ask["code"], files if ask.get("language") == "shell" else None, []
    info = levels.load(known_level(ask))
    if "test" in ask:                           # a Linux test that failed
        tests = info[ask["stage"]]["tests"] if ask.get("stage") in ("fix", "write") else []
        if (info["language"] != "shell" or not isinstance(ask.get("code"), str)
                or ask["test"] not in range(len(tests))):
            raise BadRequest("There is no such test.")
        return ask["code"], tests[ask["test"]]["files"], []
    if ask.get("card") is not None:
        card = ask["card"]
        if not isinstance(card, int) or not 0 <= card < len(info["lesson"]):
            raise BadRequest("There is no such lesson card.")
        card = info["lesson"][card]
        return card["code"], card.get("files", info.get("files")), []
    if ask.get("fresh"):
        return levels.fresh(info)
    return levels.read_code(info, "watch"), info.get("files"), info["meaning"]


def record(brain, ask):
    """Run code and return its recording, its story, and maybe questions."""
    code, files, meaning = what_to_run(ask)
    is_shell = files is not None        # {} still means Linux, with no files yet
    result = sandbox.record_shell(code, files) if is_shell else sandbox.record(
        code, levels.HIDE if "level" in ask else ())
    result.update(code=code, meaning=meaning, stories=[], pointers={}, questions=[])
    if result["error"]:
        result["error"]["hint"] = hints.hint_for_error(result["error"])
    if not result["steps"]:
        if not result["error"]:
            raise BadRequest("There are no commands to run yet.")
        return result
    if is_shell:
        result["stories"] = shell.tell_story(result)
        found = shell.make_questions(result) if ask.get("quiz") else []
    else:
        result["stories"] = questions.tell_story(code, result)
        result["pointers"] = questions.CodeMap(code).pointers()
        found = questions.make_questions(code, result) if ask.get("quiz") else []
        skill = levels.load(ask["level"])["skill"] if "level" in ask else None
        for q in found:
            if skill in STRUCTURES and q["skill"] not in ("loops", "conditions"):
                q["skill"] = skill
    result["questions"] = brain.pick(found) if found else []
    return result


def answer(brain, ask):
    try:
        result = brain.answer(ask["skill"], float(ask["difficulty"]),
                              bool(ask["correct"]), ask.get("mistake"))
    except (KeyError, TypeError, ValueError):
        raise BadRequest("That answer didn't make sense.")
    result["hint"] = hints.MISTAKES.get(ask.get("mistake"))
    return result


def check(brain, ask):
    level, stage = known_level(ask), ask.get("stage")
    if stage not in ("fix", "write") or not isinstance(ask.get("code"), str):
        raise BadRequest("Nothing to check.")
    info = levels.load(level)
    task, is_shell = info[stage], info["language"] == "shell"
    result = (shell.check(ask["code"], task["tests"]) if is_shell else
              sandbox.check(ask["code"], task["function"], task["tests"], info.get("data")))
    if result["error"]:
        result["error"]["hint"] = hints.hint_for_error(result["error"])
    failed = next(((row, test) for row, test in zip(result["results"], task["tests"])
                   if not row["ok"]), None)
    result["passed"] = not result["error"] and bool(result["results"]) and failed is None
    # 'rerun' is what the browser sends back to watch the failing test.
    if failed and is_shell:
        result["rerun"] = {"level": level, "stage": stage, "code": ask["code"],
                           "test": task["tests"].index(failed[1])}
    elif failed:
        row, test = failed
        row["hint"] = hints.hint_for_result(row)
        # The player's own code plus one line that runs the failing test.
        result["rerun"] = {"code": ask["code"].rstrip() +
                           f"\n\nresult = {toolbox.call(info, stage, test)}\n"}
    if result["passed"]:
        result["xp"] = brain.finish(level, stage)
        if result["xp"]:
            brain.answer(info["skill"], 45 if stage == "fix" else 60, True)
    return result


def finish(brain, ask):
    if ask.get("stage") not in ("learn", "watch", "predict"):
        raise BadRequest("Fix and Write are finished by passing the tests.")
    return {"xp": brain.finish(known_level(ask), ask["stage"])}


def solution(brain, ask):
    name = {"fix": "fixed", "write": "solution"}.get(ask.get("stage"))
    if not name:
        raise BadRequest("There is no solution for that stage.")
    return {"code": levels.read_code(levels.load(known_level(ask)), name)}


ACTIONS = {"home": home, "level": open_level, "record": record, "answer": answer,
           "check": check, "finish": finish, "solution": solution}


# ---------- the plumbing ----------

class Handler(BaseHTTPRequestHandler):
    def from_this_computer(self):
        """Other websites must not be able to run code through your browser."""
        port = self.server.server_address[1]
        hosts = (f"localhost:{port}", f"127.0.0.1:{port}")
        origin = self.headers.get("Origin")
        return (self.headers.get("Host") in hosts and
                (origin is None or origin in [f"http://{h}" for h in hosts]))

    def reply(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status, data):
        self.reply(status, json.dumps(data).encode(), "application/json")

    def do_GET(self):
        page = PAGES.get(self.path.split("?")[0])
        if not self.from_this_computer() or not page:
            return self.reply(404, b"Not found", "text/plain")
        with open(os.path.join(HERE, "web", page[0]), "rb") as f:
            self.reply(200, f.read(), page[1])

    def do_POST(self):
        action = ACTIONS.get(self.path.removeprefix("/api/"))
        is_json = self.headers.get("Content-Type", "").startswith("application/json")
        if not self.from_this_computer() or not is_json or not action:
            return self.reply_json(404, {"problem": "Not found"})
        brain = None
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 <= size <= MAX_BODY:
                raise BadRequest("That code is too long.")
            ask = json.loads(self.rfile.read(size))
            if not isinstance(ask, dict):
                raise BadRequest("That request didn't make sense.")
            brain = Brain(DATABASE)
            self.reply_json(200, action(brain, ask))
        except (BadRequest, json.JSONDecodeError) as e:
            self.reply_json(400, {"problem": str(e)})
        finally:
            if brain:
                brain.close()

    def log_message(self, *args):
        pass        # keep the terminal quiet


def main():
    address = f"http://localhost:{PORT}"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit(f"Port {PORT} is busy. Try:  PORT=8001 python3 server.py")
    if not sandbox.box():
        print("Note: bwrap isn't available, so code runs without the locked box.")
        print("Only run code you trust. The Linux levels are off until you install it:")
        print("  sudo apt install bubblewrap")
    print(f"Kaizen is running at {address}\nPress Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, webbrowser.open, [address]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")


if __name__ == "__main__":
    main()
