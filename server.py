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

from engine import hints, levels, questions, sandbox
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
        "levels": [{"id": lv["id"], "title": lv["title"], "chapter": lv["chapter"], "skill": lv["skill"],
                    "done": done.get(lv["id"], [])} for lv in all_levels],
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
            "skill": info["skill"], "done": brain.finished().get(level, []),
            "lesson": info["lesson"],
            "fix": {"task": info["fix"]["task"], "clues": info["fix"]["clues"], "code": levels.read(level, "broken.py")},
            "write": {"task": info["write"]["task"], "clues": info["write"]["clues"], "code": levels.read(level, "write.py")}}


def record(brain, ask):
    """Run code and return its recording, its story, and maybe questions."""
    skill, hide = None, ()
    meaning = []        # what each line means, in plain words
    if "level" in ask:
        info = levels.load(known_level(ask))
        skill, hide = info["skill"], levels.HIDE
        card = ask.get("card")
        if card is None:
            code = levels.fresh_code(info["id"]) if ask.get("fresh") else levels.read(info["id"], "watch.py")
            meaning = info["meaning"]
        elif isinstance(card, int) and 0 <= card < len(info["lesson"]):
            code = info["lesson"][card]["code"]
        else:
            raise BadRequest("There is no such lesson card.")
    else:
        code = ask.get("code")
        if not isinstance(code, str):
            raise BadRequest("No code was sent.")
    result = sandbox.record(code, hide)
    result.update(code=code, meaning=meaning, stories=[], pointers={}, questions=[])
    if result["error"]:
        result["error"]["hint"] = hints.hint_for_error(result["error"])
    if result["steps"]:
        result["stories"] = questions.tell_story(code, result)
        result["pointers"] = questions.CodeMap(code).pointers()
        if ask.get("quiz"):
            found = questions.make_questions(code, result)
            for q in found:
                if skill in STRUCTURES and q["skill"] not in ("loops", "conditions"):
                    q["skill"] = skill
            result["questions"] = brain.pick(found)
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
    task = levels.load(level)[stage]
    result = sandbox.check(ask["code"], task["function"], task["tests"])
    if result["error"]:
        result["error"]["hint"] = hints.hint_for_error(result["error"])
    failed = next(((row, test) for row, test in zip(result["results"], task["tests"])
                   if not row["ok"]), None)
    result["passed"] = not result["error"] and bool(result["results"]) and failed is None
    if failed:
        row, test = failed
        row["hint"] = hints.hint_for_result(row)
        arguments = ", ".join(repr(a) for a in test["args"])
        # The player's own code plus one line that runs the failing test.
        result["rerun"] = (ask["code"].rstrip() +
                           f"\n\nresult = {task['function']}({arguments})\n")
    if result["passed"]:
        result["xp"] = brain.finish(level, stage)
        if result["xp"]:
            brain.answer(levels.load(level)["skill"], 45 if stage == "fix" else 60, True)
    return result


def finish(brain, ask):
    if ask.get("stage") not in ("learn", "watch", "predict"):
        raise BadRequest("Fix and Write are finished by passing the tests.")
    return {"xp": brain.finish(known_level(ask), ask["stage"])}


def solution(brain, ask):
    name = {"fix": "fixed.py", "write": "solution.py"}.get(ask.get("stage"))
    if not name:
        raise BadRequest("There is no solution for that stage.")
    return {"code": levels.read(known_level(ask), name)}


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
        print("Only run code you trust.")
    print(f"The game is running at {address}\nPress Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, webbrowser.open, [address]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")


if __name__ == "__main__":
    main()
