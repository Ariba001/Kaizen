"""THE BRAIN: remembers how you are doing and decides what you need next.

No AI here, just three simple ideas:
  1. Every skill has a score from 0 to 100 (the Elo idea from chess).
  2. Every skill has a review date, which moves further away as you improve.
  3. Skills depend on each other, so struggling sends you one skill back.
"""
import random
import sqlite3
import time

# Each skill, and the skills it is built on.
SKILLS = {
    "variables": [],
    "conditions": ["variables"],
    "loops": ["variables", "conditions"],
    "strings": ["variables"],
    "lists": ["variables", "loops"],
    "functions": ["variables"],
    "dictionaries": ["lists"],
    "recursion": ["functions", "conditions"],
    "stacks": ["lists"],
    "queues": ["lists"],
    "linked lists": ["lists", "functions"],
    "trees": ["linked lists", "recursion"],
    "graphs": ["queues", "dictionaries"],
    "arrays": ["lists"],
    "slicing arrays": ["arrays"],
    "masks": ["slicing arrays", "conditions"],
    "array maths": ["arrays"],
    "broadcasting": ["array maths"],
    "axes": ["array maths"],
    "reshaping": ["arrays"],
    "images": ["masks", "broadcasting"],
    "tables": ["dictionaries", "arrays"],
    "picking rows": ["tables"],
    "filtering tables": ["tables", "masks"],
    "new columns": ["tables", "array maths"],
    "missing data": ["filtering tables"],
    "grouping": ["filtering tables"],
    "joining tables": ["tables"],
    "cleaning data": ["missing data", "grouping"],
    "line charts": ["lists", "functions"],
    "chart labels": ["line charts"],
    "kinds of chart": ["line charts"],
    "honest charts": ["kinds of chart"],
    "many charts": ["kinds of chart", "chart labels"],
    "vectors": ["array maths"],
    "dot product": ["vectors"],
    "matrices": ["dot product", "reshaping"],
    "slopes": ["functions"],
    "chain rule": ["slopes"],
    "chances": ["variables"],
    "spread": ["masks", "array maths"],
    "fitting a line": ["array maths", "spread"],
    "gradient descent": ["fitting a line", "slopes"],
    "fit and predict": ["fitting a line"],
    "fair testing": ["fit and predict"],
    "yes or no models": ["fitting a line", "chances"],
    "nearest neighbours": ["vectors", "masks"],
    "overfitting": ["fair testing"],
    "judging models": ["yes or no models"],
    "decision trees": ["masks", "yes or no models"],
    "forests": ["decision trees"],
    "scaling": ["spread", "nearest neighbours"],
    "categories": ["fit and predict", "masks"],
    "pipelines": ["scaling", "fair testing"],
    "cross-validation": ["fair testing"],
    "naive Bayes": ["chances"],
    "support vectors": ["yes or no models"],
    "clusters": ["nearest neighbours"],
    "squeezing columns": ["dot product", "spread"],
    "a full project": ["pipelines", "cross-validation"],
    "one neuron": ["dot product", "yes or no models"],
    "tensors": ["reshaping", "axes"],
    "activations": ["one neuron"],
    "layers": ["activations", "matrices"],
    "backpropagation": ["chain rule", "one neuron"],
    "autograd": ["backpropagation", "tensors"],
    "optimisers": ["autograd", "gradient descent"],
    "training loop": ["optimisers"],
    "folders": [],
    "new files": ["folders"],
    "copy and move": ["new files"],
    "wildcards": ["copy and move"],
    "reading files": ["folders"],
    "searching": ["reading files"],
    "pipes": ["searching"],
    "permissions": ["copy and move"],
}
# In these levels, questions about values count towards the level's own skill.
STRUCTURES = {"stacks", "queues", "linked lists", "trees", "graphs", "arrays", "slicing arrays",
              "masks", "array maths", "broadcasting", "axes", "reshaping", "images",
              "tables", "picking rows", "filtering tables", "new columns", "missing data",
              "grouping", "joining tables", "cleaning data", "line charts", "chart labels",
              "kinds of chart", "honest charts", "many charts", "vectors", "dot product",
              "matrices", "slopes", "chain rule", "chances", "spread",
              "fitting a line", "gradient descent", "fit and predict", "fair testing", "yes or no models",
              "nearest neighbours", "overfitting", "judging models", "decision trees", "forests", "scaling",
              "categories", "pipelines", "cross-validation", "naive Bayes", "support vectors", "clusters",
              "squeezing columns", "a full project", "one neuron", "tensors", "activations", "layers",
              "backpropagation", "autograd", "optimisers", "training loop"}
START_SCORE = 25
STEP = 10                # the most points one answer can move a score
TARGET = 0.7             # aim for questions you'd get right 7 times out of 10
DAY = 24 * 60 * 60
REVIEW_AFTER = [600, DAY, 3 * DAY, 7 * DAY, 14 * DAY, 30 * DAY]
STAGES = ["learn", "watch", "predict", "fix", "write"]
STAGE_XP = {"learn": 20, "watch": 10, "predict": 30, "fix": 40, "write": 60}


def chance(score, difficulty):
    """How likely are you to get this right? Equal score and difficulty = 50%."""
    return 1 / (1 + 10 ** ((difficulty - score) / 40))


class Brain:
    def __init__(self, path="progress.db"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS skills (
                name TEXT PRIMARY KEY, score REAL, box INTEGER, due REAL);
            CREATE TABLE IF NOT EXISTS answers (
                id INTEGER PRIMARY KEY, time REAL, skill TEXT, difficulty REAL,
                correct INTEGER, mistake TEXT, xp INTEGER);
            CREATE TABLE IF NOT EXISTS stages (
                level TEXT, stage TEXT, xp INTEGER, PRIMARY KEY (level, stage));
        """)

    def close(self):
        self.db.close()

    # ----- skills -----

    def skill(self, name):
        row = self.db.execute("SELECT * FROM skills WHERE name = ?", (name,)).fetchone()
        return dict(row) if row else {"name": name, "score": START_SCORE, "box": 0, "due": None}

    def answer(self, skill, difficulty, correct, mistake=None, now=None):
        """Learn from one answer. Returns what changed."""
        if skill not in SKILLS:
            raise ValueError("unknown skill")
        now = now or time.time()
        me = self.skill(skill)
        surprise = (1 if correct else 0) - chance(me["score"], difficulty)
        score = max(0, min(100, me["score"] + STEP * surprise))
        box, due = me["box"], me["due"]
        if not correct:
            box, due = 0, now + REVIEW_AFTER[0]
        elif due is None or now >= due:     # only a review that was due counts
            box = min(box + 1, len(REVIEW_AFTER) - 1)
            due = now + REVIEW_AFTER[box]
        combo = self.combo() + 1 if correct else 0
        xp = 10 + 2 * min(combo - 1, 5) if correct else 0
        with self.db:
            self.db.execute("REPLACE INTO skills VALUES (?, ?, ?, ?)", (skill, score, box, due))
            self.db.execute(
                "INSERT INTO answers (time, skill, difficulty, correct, mistake, xp) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (now, skill, difficulty, int(correct), mistake, xp))
        return {"skill": skill, "before": round(me["score"]), "after": round(score),
                "combo": combo, "xp": xp, "total_xp": self.xp()}

    def combo(self):
        count = 0
        for row in self.db.execute("SELECT correct FROM answers ORDER BY id DESC LIMIT 100"):
            if not row["correct"]:
                break
            count += 1
        return count

    def habit(self):
        """The mistake you make most, if it keeps happening."""
        row = self.db.execute(
            "SELECT mistake, COUNT(*) n FROM (SELECT * FROM answers ORDER BY id DESC LIMIT 30) "
            "WHERE mistake IS NOT NULL GROUP BY mistake ORDER BY n DESC").fetchone()
        return row["mistake"] if row and row["n"] >= 3 else None

    # ----- levels -----

    def finish(self, level, stage):
        """Mark a stage as done. XP is only given the first time."""
        with self.db:
            new = self.db.execute("INSERT OR IGNORE INTO stages VALUES (?, ?, ?)",
                                  (level, stage, STAGE_XP[stage])).rowcount
        return STAGE_XP[stage] if new else 0

    def finished(self):
        done = {}
        for row in self.db.execute("SELECT level, stage FROM stages"):
            done.setdefault(row["level"], []).append(row["stage"])
        return done

    def xp(self):
        a = self.db.execute("SELECT COALESCE(SUM(xp), 0) FROM answers").fetchone()[0]
        return a + self.db.execute("SELECT COALESCE(SUM(xp), 0) FROM stages").fetchone()[0]

    # ----- decisions -----

    def pick(self, questions, count=6, rng=random):
        """Choose questions near your level, and avoid repeating one line."""
        def fit(q):
            return abs(chance(self.skill(q["skill"])["score"], q["difficulty"]) - TARGET)
        pool = sorted(questions, key=lambda q: fit(q) + rng.random() * 0.15)
        chosen, per_line, steps = [], {}, set()
        for most in (1, 2, 3):
            for q in pool:
                if len(chosen) == count:
                    break
                if q["step"] in steps or per_line.get((q["line"], q["kind"]), 0) >= most:
                    continue
                chosen.append(q)
                steps.add(q["step"])
                per_line[(q["line"], q["kind"])] = per_line.get((q["line"], q["kind"]), 0) + 1
        return sorted(chosen, key=lambda q: q["step"])

    def recommend(self, levels, now=None):
        """What to play next, and the reason, which is shown to the player."""
        now = now or time.time()
        done = self.finished()

        def level_for(skill):
            return next((lv for lv in levels if lv["skill"] == skill), None)

        last = self.db.execute("SELECT skill FROM answers ORDER BY id DESC LIMIT 1").fetchone()
        if last:
            skill = last["skill"]
            recent = [r["correct"] for r in self.db.execute(
                "SELECT correct FROM answers WHERE skill = ? ORDER BY id DESC LIMIT 4", (skill,))]
            if len(recent) == 4 and sum(recent) <= 1 and SKILLS[skill]:
                weakest = min(SKILLS[skill], key=lambda s: self.skill(s)["score"])
                level = level_for(weakest)
                if level:
                    return {"level": level["id"], "stage": "predict", "reason":
                            f"{skill.capitalize()} is being tough. A quick round of "
                            f"{weakest} will make it easier."}
        for row in self.db.execute("SELECT name FROM skills WHERE due <= ? ORDER BY due", (now,)):
            level = level_for(row["name"])
            if level and "predict" in done.get(level["id"], []):
                return {"level": level["id"], "stage": "predict", "reason":
                        f"Time to refresh {row['name']} before it fades."}
        for level in levels:
            for stage in STAGES:
                if stage not in done.get(level["id"], []):
                    started = level["id"] in done
                    return {"level": level["id"], "stage": stage, "reason":
                            "Pick up where you left off." if started else "Your next level."}
        weakest = min(SKILLS, key=lambda s: self.skill(s)["score"])
        return {"level": level_for(weakest)["id"], "stage": "predict", "reason":
                f"You've finished every level. {weakest.capitalize()} is your weakest skill."}
