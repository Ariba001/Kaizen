"""Checks that the game itself is correct. Run:  python3 -m unittest"""
import itertools
import random
import unittest

from engine import levels, questions, sandbox
from engine.brain import SKILLS, Brain, chance


class Levels(unittest.TestCase):
    def test_every_level_can_be_played(self):
        for lv in levels.all_levels():
            with self.subTest(lv["id"]):
                self.assertIn(lv["skill"], SKILLS)
                for stage, bad, good in (("fix", "broken.py", "fixed.py"),
                                         ("write", "write.py", "solution.py")):
                    task = lv[stage]
                    def passes(file):
                        r = sandbox.check(levels.read(lv["id"], file), task["function"], task["tests"])
                        return bool(r["results"]) and all(x["ok"] for x in r["results"])
                    self.assertFalse(passes(bad), bad)
                    self.assertTrue(passes(good), good)

    def test_every_line_is_explained_and_every_lesson_runs(self):
        for lv in levels.all_levels():
            code = levels.read(lv["id"], "watch.py").rstrip("\n").split("\n")
            self.assertEqual(len(code), len(lv["meaning"]), lv["id"])
            for line, meaning in zip(code, lv["meaning"]):
                self.assertEqual(bool(line.strip()), bool(meaning), (lv["id"], line))
            self.assertTrue(lv["fix"]["clues"] and lv["write"]["clues"])
            for card in lv["lesson"]:
                rec = sandbox.record(card["code"], levels.HIDE)
                self.assertIsNone(rec["error"], (lv["id"], card["title"]))
                self.assertFalse(rec["stopped"])
                self.assertGreaterEqual(len(set(card["choices"])), 2)

    def test_every_variation_runs_and_gives_questions(self):
        for lv in levels.all_levels():
            original = levels.read(lv["id"], "watch.py")
            for combo in itertools.product(*[s["options"] for s in lv["swap"]]):
                code = original
                for swap, option in zip(lv["swap"], combo):
                    self.assertEqual(code.count(swap["find"]), 1, (lv["id"], swap["find"]))
                    code = code.replace(swap["find"], option)
                rec = sandbox.record(code, levels.HIDE)
                self.assertIsNone(rec["error"])
                self.assertFalse(rec["stopped"])
                qs = questions.make_questions(code, rec)
                self.assertGreaterEqual(len(qs), 4, (lv["id"], combo))
                for q in qs:
                    self.assertIn(q["skill"], SKILLS)
                    self.assertEqual(sum(c["correct"] for c in q["choices"]), 1)
                    texts = [c["text"] for c in q["choices"]]
                    self.assertEqual(len(texts), len(set(texts)))


class Recorder(unittest.TestCase):
    def test_two_names_one_list(self):
        rec = sandbox.record("a = [1]\nb = a\n")
        found = rec["steps"][-1]["frames"][0]["vars"]
        self.assertEqual(found["a"], found["b"])

    def test_objects_are_told_simply(self):
        code = ("class Clue:\n    def __init__(self, place):\n        self.place = place\n"
                "        self.next = None\n\na = Clue('tree')\nb = Clue('rock')\na.next = b\na = a.next\n")
        rec = sandbox.record(code, levels.HIDE)
        told = [s["changed"] for s in questions.tell_story(code, rec)]
        self.assertEqual(told[-4:], ["a is now Clue 'tree'.", "b is now Clue 'rock'.",
                                     "a.next changed from None to Clue 'rock'.",
                                     "a changed from Clue 'tree' to Clue 'rock'."])

    def test_endless_loop_stops(self):
        self.assertTrue(sandbox.record("while True:\n    pass")["stopped"])

    def test_errors_are_reported(self):
        self.assertEqual(sandbox.record("x = 1 / 0")["error"]["type"], "ZeroDivisionError")
        self.assertEqual(sandbox.record("x = (")["error"]["type"], "SyntaxError")

    def test_no_question_about_a_crash(self):
        code = "def f(x):\n    return x / 0\ny = f(3)\n"
        self.assertEqual(questions.make_questions(code, sandbox.record(code)), [])


class Learning(unittest.TestCase):
    def setUp(self):
        self.brain = Brain(":memory:")
        self.addCleanup(self.brain.close)

    def test_scores_move_the_right_way(self):
        self.assertGreater(self.brain.answer("loops", 30, True)["after"], 25)
        self.assertLess(self.brain.answer("lists", 30, False)["after"], 25)
        self.assertAlmostEqual(chance(50, 50), 0.5)

    def test_struggling_sends_you_back_a_skill(self):
        for _ in range(4):
            self.brain.answer("recursion", 40, False)
        got = self.brain.recommend(levels.all_levels())
        level = levels.load(got["level"])
        self.assertIn(level["skill"], SKILLS["recursion"])

    def test_review_comes_back_and_moves_further_away(self):
        self.brain.answer("loops", 30, True, now=1000)
        first = self.brain.skill("loops")["due"] - 1000
        self.brain.answer("loops", 30, True, now=1001)
        self.assertEqual(self.brain.skill("loops")["due"] - 1000, first)
        later = 1000 + first
        self.brain.answer("loops", 30, True, now=later)
        self.assertGreater(self.brain.skill("loops")["due"] - later, first)

    def test_better_players_get_harder_questions(self):
        qs = [{"skill": "loops", "difficulty": d, "step": d, "line": d, "kind": "value"}
              for d in range(5, 95, 5)]
        average = lambda: sum(q["difficulty"] for q in self.brain.pick(qs, rng=random.Random(1))) / 6
        easy = average()
        for _ in range(40):
            self.brain.answer("loops", 80, True)
        self.assertGreater(average(), easy + 20)

    def test_stage_xp_is_given_once(self):
        self.assertGreater(self.brain.finish("x", "watch"), 0)
        self.assertEqual(self.brain.finish("x", "watch"), 0)


if __name__ == "__main__":
    unittest.main()
