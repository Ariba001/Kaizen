"""THE DEMO BUILDER: makes a copy of the game that needs no server.

    python3 demo/build.py

It plays every level once with the real engine and saves the recordings in
site/, together with the web page. Any free host for plain files can serve that
folder. demo.js then answers the questions that server.py normally answers.
"""
import itertools
import json
import os
import shutil
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")
sys.path.insert(0, ROOT)
import server
from engine import brain, hints, levels

REPO = "https://github.com/Ariba001/Kaizen"


class Everything(brain.Brain):
    """Keeps all the questions. The browser picks the ones that suit the player."""
    def pick(self, questions, *_):
        return questions


class Chosen:
    """Stands in for `random`, and gives the values we want, in order."""
    def __init__(self, values):
        self.values = iter(values)

    def choice(self, _):
        return next(self.values)


def play(job):
    """Record one thing: a lesson card, the whole program, or one Predict round."""
    ask, values = job
    if values is not None:
        real = levels.fresh
        levels.fresh = lambda info: real(info, Chosen(values))
    try:
        result = server.record(Everything(":memory:"), ask)
    finally:
        if values is not None:
            levels.fresh = real
    if result["error"] or result["stopped"] or not result["steps"]:
        raise SystemExit(f"Could not record {ask}: {result['error']}")
    return result


def jobs_for(info):
    level = {"level": info["id"]}
    yield level, None
    for n in range(len(info["lesson"])):
        yield {**level, "card": n}, None
    for values in itertools.product(*[s["options"] for s in info["swap"]]):
        yield {**level, "fresh": True, "quiz": True}, values


def runs_in_a_browser(info):
    code = "".join(levels.read_code(info, name) for name in ("broken", "write", "solution"))
    return info["language"] == "python" and "torch" not in code


def save(name, data):
    with open(os.path.join(SITE, "data", name + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))


def copy_page():
    shutil.copytree(os.path.join(ROOT, "web"), SITE)
    for name in ("demo.js", "worker.js", "in_browser.py"):
        shutil.copy(os.path.join(HERE, name), SITE)
    path = os.path.join(SITE, "index.html")
    with open(path, encoding="utf-8") as f:
        page = f.read()
    # The demo lives in a folder of the website, so its addresses can't start with /.
    page = page.replace('src="/', 'src="').replace('href="/style.css"', 'href="style.css"')
    bar = f'<p id="demo-bar">This is a demo. <span id="demo-note"></span> <a href="{REPO}">See the full game on GitHub</a></p>'
    page = page.replace("</header>", "</header>\n  " + bar)
    page = page.replace('<script src="draw.js">', '<script src="demo.js"></script>\n  <script src="draw.js">')
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    open(os.path.join(SITE, ".nojekyll"), "w").close()      # GitHub: serve the files as they are


def pack_engine():
    """The engine and the levels, for running the player's code in the browser."""
    with zipfile.ZipFile(os.path.join(SITE, "kaizen.zip"), "w", zipfile.ZIP_DEFLATED) as pack:
        pack.write(os.path.join(ROOT, "server.py"), "server.py")
        for folder in ("engine", "levels"):
            for place, _, names in os.walk(os.path.join(ROOT, folder)):
                for name in names:
                    if name.endswith((".py", ".json", ".sh")):
                        path = os.path.join(place, name)
                        pack.write(path, os.path.relpath(path, ROOT))


def main():
    shutil.rmtree(SITE, ignore_errors=True)
    copy_page()
    os.mkdir(os.path.join(SITE, "data"))
    pack_engine()
    nobody = Everything(":memory:")
    all_levels = levels.all_levels()
    jobs = [job for info in all_levels for job in jobs_for(info)]
    with ProcessPoolExecutor(8) as workers:
        recorded = list(zip(jobs, workers.map(play, jobs)))
    for info in all_levels:
        mine = [(ask, r) for (ask, _), r in recorded if ask["level"] == info["id"]]
        save(info["id"], {
            "level": server.open_level(nobody, {"level": info["id"]}),
            "watch": mine[0][1],
            "cards": [r for ask, r in mine if "card" in ask],
            "rounds": [r for ask, r in mine if "fresh" in ask],
            "solution": {stage: server.solution(nobody, {"level": info["id"], "stage": stage}) for stage in ("fix", "write")},
            "data": info.get("data"),
            "runs": runs_in_a_browser(info)})
    save("home", {**server.home(nobody, {}), "needs": brain.SKILLS, "start": brain.START_SCORE, "step": brain.STEP,
                  "target": brain.TARGET, "reviewAfter": brain.REVIEW_AFTER, "stageXp": brain.STAGE_XP,
                  "mistakes": hints.MISTAKES, "timeUp": hints.ERRORS["TimeUp"]})
    size = sum(os.path.getsize(os.path.join(p, n)) for p, _, names in os.walk(SITE) for n in names)
    print(f"site/ is ready: {len(all_levels)} levels, {len(jobs)} recordings, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
