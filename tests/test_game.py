"""Checks that the game itself is correct. Run:  python3 -m unittest"""
import ast
import itertools
import random
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from engine import hints, levels, questions, sandbox, shell, slips, toolbox
from engine.brain import SKILLS, Brain, chance


def run_level(lv, code, files):
    if lv["language"] == "shell":
        return sandbox.record_shell(code, files)
    return sandbox.record(code, levels.HIDE)


def run_check(lv, code, task):
    if lv["language"] == "shell":
        return shell.check(code, task["tests"])
    return sandbox.check(code, task["function"], task["tests"], lv.get("data"))


def at_once(work, jobs):
    """Do several jobs at the same time, and give the results in order."""
    with ThreadPoolExecutor(4) as workers:
        return list(workers.map(work, jobs))


class Levels(unittest.TestCase):
    def test_every_level_can_be_played(self):
        jobs = [(lv, file, stage) for lv in levels.all_levels() for file, stage in (
            ("broken", "fix"), ("fixed", "fix"), ("write", "write"), ("solution", "write"))]
        checked = at_once(lambda job: run_check(job[0], levels.read_code(job[0], job[1]), job[0][job[2]]), jobs)
        results = {(lv["id"], file): r for (lv, file, _), r in zip(jobs, checked)}
        for lv in levels.all_levels():
            with self.subTest(lv["id"]):
                self.assertIn(lv["skill"], SKILLS)
                for bad, good in (("broken", "fixed"), ("write", "solution")):
                    def passes(file):
                        r = results[lv["id"], file]
                        return bool(r["results"]) and all(x["ok"] for x in r["results"])
                    self.assertFalse(passes(bad), bad)
                    self.assertTrue(passes(good), good)

    def test_every_line_is_explained_and_every_lesson_runs(self):
        for lv in levels.all_levels():
            code = levels.read_code(lv, "watch").rstrip("\n").split("\n")
            self.assertEqual(len(code), len(lv["meaning"]), lv["id"])
            for line, meaning in zip(code, lv["meaning"]):
                self.assertEqual(bool(line.strip()), bool(meaning), (lv["id"], line))
            self.assertTrue(lv["fix"]["clues"] and lv["write"]["clues"])
        jobs = [(lv, card) for lv in levels.all_levels() for card in lv["lesson"]]
        recordings = at_once(lambda job: run_level(job[0], job[1]["code"], job[1].get("files", job[0].get("files"))), jobs)
        for (lv, card), rec in zip(jobs, recordings):
            self.assertIsNone(rec["error"], (lv["id"], card["title"]))
            self.assertFalse(rec["stopped"])
            self.assertGreaterEqual(len(set(card["choices"])), 2)

    def test_every_part_lists_its_tools(self):
        for lv in levels.all_levels():
            for stage, part in toolbox.parts(lv).items():
                with self.subTest((lv["id"], stage)):
                    self.assertTrue(part["asks"] or stage in ("watch", "predict"))
                    for tool in part["tools"]:
                        # These two are the "I don't know this one" answers.
                        self.assertNotIn(tool["does"], ("runs", "is something this value can do"))

    def test_every_variation_runs_and_gives_questions(self):
        jobs = []
        for lv in levels.all_levels():
            original = levels.read_code(lv, "watch")
            for combo in itertools.product(*[s["options"] for s in lv["swap"]]):
                code, files, is_shell = original, None, lv["language"] == "shell"
                if is_shell:
                    chosen = [(s["find"], o) for s, o in zip(lv["swap"], combo)]
                    code, files, _ = levels.swap_shell(code, lv["files"], lv["meaning"], chosen)
                else:
                    for swap, option in zip(lv["swap"], combo):
                        self.assertEqual(code.count(swap["find"]), 1, (lv["id"], swap["find"]))
                        code = code.replace(swap["find"], option)
                jobs.append((lv, code, files, is_shell, combo))
        recordings = at_once(lambda job: run_level(*job[:3]), jobs)
        for (lv, code, files, is_shell, combo), rec in zip(jobs, recordings):
            with self.subTest((lv["id"], combo)):
                self.assertIsNone(rec["error"])
                self.assertFalse(rec["stopped"])
                qs = shell.make_questions(rec) if is_shell else questions.make_questions(code, rec)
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


@unittest.skipUnless(sandbox.LIBS, "run ./setup_libs.sh first")
class Arrays(unittest.TestCase):
    START = "import numpy as np\ngrid = np.array([[1, 2, 3], [4, 5, 6]])\n"

    def run_it(self, line):
        rec = sandbox.record(self.START + line)
        self.assertIsNone(rec["error"])
        return rec["steps"][3]          # just before `line` runs

    def test_picked_cells(self):
        self.assertEqual(self.run_it("a = grid[1:, :2]")["picks"], {"grid": [3, 4]})
        self.assertEqual(self.run_it("a = grid[grid > 4]")["picks"], {"grid": [4, 5]})
        self.assertEqual(self.run_it("a = grid.T")["picks"], {"grid": [0, 3, 1, 4, 2, 5]})

    def test_axis_and_stretch(self):
        self.assertEqual(self.run_it("a = grid.sum(axis=1)")["axis"], {"name": "grid", "axis": 1})
        rec = sandbox.record(self.START + "row = np.array([1, 2, 3])\na = grid + row")
        self.assertEqual(rec["steps"][4]["stretch"], {"row": [2, 3]})

    def test_looking_never_runs_the_players_code_twice(self):
        rec = sandbox.record(self.START + "def f():\n    print('hi')\n    return 0\na = grid[f()]")
        self.assertEqual(rec["output"], "hi\n")

    def test_the_other_axis_is_offered_as_a_wrong_answer(self):
        code = self.START + "a = grid.sum(axis=0)\n"
        found = questions.make_questions(code, sandbox.record(code))
        choices = {c["text"]: c["mistake"] for q in found if q["kind"] == "value" for c in q["choices"]}
        self.assertEqual(choices["[5, 7, 9]"], None)
        self.assertEqual(choices["[6, 15]"], "wrong-axis")

    def test_checking(self):
        def check(line, want):
            code = f"import numpy as np\ndef f(a):\n    return {line}"
            return sandbox.check(code, "f", [{"args": [[1, 2]], "expect": want}], "arrays")["results"][0]["ok"]
        self.assertTrue(check("a * 1.1", [1.1, 2.2]))
        self.assertFalse(check("a.reshape(2, 1)", [1, 2]))
        self.assertFalse(check("a > 1", [0, 1]))
        self.assertTrue(check("np.array(['x', 'y'])", ["x", "y"]))
        self.assertFalse(check("np.array(['x', 'z'])", ["x", "y"]))
        self.assertFalse(check("'x'", 3))


@unittest.skipUnless(sandbox.LIBS, "run ./setup_libs.sh first")
class Tables(unittest.TestCase):
    START = ("import pandas as pd\n"
             "homes = pd.DataFrame({'town': ['Rome', 'Oslo', 'Lima'], 'price': [3, 9, 1]})\n"
             "more = pd.DataFrame({'town': ['Rome', 'Rome', 'Cork'], 'n': [1, 2, 3]})\n")

    def run_it(self, line):
        rec = sandbox.record(self.START + line)
        self.assertIsNone(rec["error"])
        return rec["steps"][4]          # just before `line` runs

    def test_picked_cells(self):
        self.assertEqual(self.run_it("a = homes[homes['price'] < 5]")["picks"], {"homes": [0, 1, 4, 5]})
        self.assertEqual(self.run_it("a = homes.loc[1, 'town']")["picks"], {"homes": [2]})
        self.assertEqual(self.run_it("a = homes.sort_values('price').head(1)")["picks"], {"homes": [4, 5]})

    def test_groups_and_matches(self):
        self.assertEqual(self.run_it("a = more.groupby('town').size()")["groups"], {"name": "more", "codes": [1, 1, 0]})
        match = self.run_it("a = homes.merge(more, on='town', how='left')")["match"]
        self.assertEqual((match["pairs"], match["from"]), ([[0, 0], [0, 1]], [0, 0, 1, 2]))

    def test_looking_never_runs_the_players_code_twice(self):
        rec = sandbox.record(self.START + "def f():\n    print('hi')\n    return 0\na = homes.loc[f()]")
        self.assertEqual(rec["output"], "hi\n")

    def test_the_other_join_is_offered_as_a_wrong_answer(self):
        code = self.START + "a = homes.merge(more, on='town')\n"
        found = questions.make_questions(code, sandbox.record(code))
        mistakes = {c["mistake"] for q in found if q["kind"] == "value" for c in q["choices"]}
        self.assertIn("wrong-join", mistakes)

    def test_printed_lines_have_one_line_answers(self):
        code = self.START + "print(len(homes), homes['price'].sum())\n"
        found = [q for q in questions.make_questions(code, sandbox.record(code)) if q["kind"] == "output"]
        self.assertTrue(found)
        self.assertFalse([c for q in found for c in q["choices"] if "\n" in c["text"]])

    def test_checking(self):
        def check(line, want):
            code = f"import pandas as pd\ndef f(t):\n    return {line}"
            return sandbox.check(code, "f", [{"args": [{"a": [1, 2]}], "expect": want}], "tables")["results"][0]["ok"]
        self.assertTrue(check("t[t['a'] > 1]", {"a": [2]}))     # row labels don't matter
        self.assertTrue(check("t['a'].shift()", {"series": {"0": None, "1": 1}}))
        self.assertFalse(check("t['a']", {"a": [1, 2]}))        # a column is not a table
        self.assertFalse(check("t[::-1]", {"a": [1, 2]}))
        self.assertFalse(check("t", 3))


@unittest.skipUnless(sandbox.LIBS, "run ./setup_libs.sh first")
class Charts(unittest.TestCase):
    START = "import matplotlib.pyplot as plt\nfig, ax = plt.subplots()\n"

    def last(self, code):
        rec = sandbox.record(self.START + code)
        self.assertIsNone(rec["error"])
        return rec, rec["steps"][-1]["chart"]

    def test_the_facts_come_from_the_chart(self):
        _, view = self.last("ax.plot([1, 2], [3, 5], label='a')\nax.legend()\nax.bar(['x', 'y'], [2, 4])")
        panel = view["facts"]["panels"][0]
        self.assertEqual(panel["lines"], [{"x": ["1", "2"], "y": ["3", "5"]}])
        self.assertEqual(panel["legend"], ["a"])
        self.assertEqual([b["height"] for b in panel["groups"][0]["bars"]], ["2", "4"])
        self.assertFalse(panel["groups"][0]["histogram"])

    def test_every_new_piece_gets_a_frame_inside_the_picture(self):
        for line in ("ax.plot([1, 2], [3, 5])", "ax.scatter([1, 2], [3, 5])", "ax.hist([1, 2, 2])",
                     "ax.bar(['a'], [1])", "ax.set_title('hi')", "ax.set_ylabel('hi')"):
            _, view = self.last(line)
            with self.subTest(line):
                (x, y, wide, high), = view["fresh"]
                self.assertTrue(0 <= x <= x + wide <= 1 and 0 <= y <= y + high <= 1)

    def test_a_new_picture_only_after_a_change(self):
        rec, _ = self.last("a = 1\nb = 2\nax.set_title('hi')\nc = 3")
        self.assertEqual(len(rec["images"]), 2)

    def test_many_changes_still_finish(self):
        rec, view = self.last("for n in range(150):\n    ax.plot([0, 1], [n, n])")
        self.assertFalse(rec["stopped"])
        self.assertEqual(len(view["facts"]["panels"][0]["lines"]), 150)

    def test_the_place_in_the_figure(self):
        _, view = self.last("fig, axes = plt.subplots(2, 2)\naxes[1, 0].plot([1, 2])")
        panels = view["facts"]["panels"]
        self.assertEqual([p["place"] for p in panels if p["lines"]], ["bottom left"])

    def test_checking(self):
        def check(body, want):
            code = f"import matplotlib.pyplot as plt\ndef f(a):\n    {body}"
            return sandbox.check(code, "f", [{"args": [[1, 2]], "expect": want}], "charts")["results"][0]
        line = [{"lines": [[[1, 2], [1, 2]]]}]
        self.assertTrue(check("fig, ax = plt.subplots(); ax.plot(a, a); return ax", line)["ok"])
        self.assertTrue(check("plt.plot(a, a)", line)["ok"])           # nothing returned is fine too
        self.assertFalse(check("fig, ax = plt.subplots(); return ax", line)["ok"])
        self.assertIn("no chart", check("pass", line)["got"])


class Slips(unittest.TestCase):
    def step(self, **values):
        names, heap = {}, {}
        for i, (name, value) in enumerate(values.items()):
            if isinstance(value, list):
                grid = isinstance(value[0], list)
                cells = [str(c) for row in value for c in row] if grid else [str(c) for c in value]
                heap[str(i)] = {"kind": "array", "cells": cells,
                                "shape": [len(value), len(value[0])] if grid else [len(value)]}
                names[name] = {"ref": i}
            else:
                names[name] = {"type": "float", "text": str(value)}
        return {"frames": [{"vars": names}], "heap": heap}

    def slips(self, line, **values):
        return slips.slips(ast.parse(line).body[0], self.step(**values))

    def test_a_swapped_sign(self):
        self.assertIn([2, -1], self.slips("c = a + b", a=[3, 1], b=[1, 2]))
        self.assertIn(6, self.slips("c = a ** 2", a=3))

    def test_dot_product_and_matrix_mistakes(self):
        self.assertIn(12, self.slips("c = a @ b", a=[4, 1], b=[3, 3]))              # only the first pair
        self.assertIn([0, -2], self.slips("c = m @ p", m=[[0, -1], [1, 0]], p=[2, 0]))  # rows and columns mixed up
        self.assertIn(7, self.slips("c = np.linalg.norm(a)", a=[3, 4]))

    def test_it_never_runs_code_it_does_not_know(self):
        self.assertEqual(self.slips("c = open('x') + a", a=1), [])
        self.assertEqual(self.slips("c = a / b", a=1, b=0), [0])
        self.assertEqual(self.slips("c = 9 ** 9 ** 9 + a", a=1), [])

    def test_the_real_maths_agrees(self):
        """With no mistake in it, the small calculator gives Python's answer."""
        names = {"a": 7.0, "b": 2.0}
        for sum_ in ("a + b * 3", "-(a - b) / 4", "round(a / 3, 2)", "a // b ** 2"):
            self.assertAlmostEqual(slips.work_out(ast.parse(sum_, mode="eval").body, names), eval(sum_, dict(names)))


class Models(unittest.TestCase):
    CODE = ("import numpy as np\nfrom sklearn.linear_model import LinearRegression\n"
            "x = np.array([[1], [2], [3]])\ny = np.array([3, 5, 7])\n"
            "model = LinearRegression()\nmodel.fit(x, y)\nprint(model.score(x, y) > 0.5)\n")

    @classmethod
    def setUpClass(cls):
        cls.recording = sandbox.record(cls.CODE)
        cls.steps = cls.recording["steps"]

    def test_a_model_is_told_simply(self):
        told = [s["frames"][-1]["vars"]["model"]["text"] for s in self.steps if "model" in s["frames"][-1]["vars"]]
        self.assertEqual(told[0], "LinearRegression, not trained yet")
        self.assertEqual(told[-1], "a trained LinearRegression")

    def test_only_a_trained_model_has_a_line(self):
        lines = [s["models"][0]["points"] for s in self.steps if s.get("models")]
        self.assertEqual(len(lines), 2)
        for x, y in lines[0]:
            self.assertAlmostEqual(y, 2 * x + 1, places=2)

    def test_a_tool_that_learned_words_does_not_crash(self):
        code = ("import numpy as np\nfrom sklearn.preprocessing import OneHotEncoder\n"
                "c = np.array([['b'], ['a']])\nt = OneHotEncoder(sparse_output=False).fit(c)\nr = t.transform(c)\n")
        self.assertIsNone(sandbox.record(code)["error"])

    def test_true_offers_false(self):
        asked = questions.make_questions(self.CODE, self.recording)[-1]
        self.assertEqual({c["text"] for c in asked["choices"]}, {"True", "False"})

    def test_sums_nobody_can_do_are_not_asked(self):
        self.assertTrue(questions.too_hard("slope_w = 2 * miss.mean()", "-22.6667"))
        self.assertFalse(questions.too_hard("slope_w = 2 * miss.mean()", "-10.0"))
        self.assertTrue(questions.too_hard("fresh = tree.score(x_test, y_test)", "0.21"))

    def test_minus_zero_is_zero(self):
        choices = questions.make_choices("-0.0", [("0.0", "a"), ("1.0", "b"), ("2.0", "c")], random.Random(1))
        self.assertEqual({c["text"] for c in choices}, {"0.0", "1.0", "2.0"})


@unittest.skipUnless(sandbox.LIBS, "run ./setup_libs.sh first")
class Tensors(unittest.TestCase):
    CODE = ("import torch\nw = torch.tensor(3.0, requires_grad=True)\nloss = w ** 2\nloss.backward()\n"
            "loss = w ** 2\nloss.backward()\nw.grad.zero_()\nprint('end')\n")

    @classmethod
    def setUpClass(cls):
        cls.recording = sandbox.record(cls.CODE)

    def test_the_slope_is_recorded(self):
        found = [s["frames"][-1]["vars"]["w"]["grad"] for s in self.recording["steps"] if "w" in s["frames"][-1]["vars"]]
        self.assertEqual(found, ["None", "None", "6.0", "6.0", "12.0", "0.0", "0.0"])
        told = [s["changed"] for s in questions.tell_story(self.CODE, self.recording)]
        self.assertIn("w.grad changed from None to 6.0.", told)

    def test_slopes_that_pile_up_are_asked_about(self):
        asked = [q for q in questions.make_questions(self.CODE, self.recording, random.Random(1)) if ".grad" in q["prompt"]]
        self.assertEqual([next(c["text"] for c in q["choices"] if c["correct"]) for q in asked], ["6.0", "12.0", "0.0"])
        self.assertIn({"text": "6.0", "correct": False, "mistake": "adds-up"}, asked[1]["choices"])
        for q in asked:
            for c in q["choices"]:
                self.assertTrue(c["correct"] or c["mistake"] in hints.MISTAKES)

    def test_slopes_of_many_weights(self):
        code = ("import torch\nw = torch.tensor([1.0, -2.0], requires_grad=True)\n"
                "loss = (w ** 2).sum()\nloss.backward()\nloss = (w ** 2).sum()\nloss.backward()\n")
        asked = [q for q in questions.make_questions(code, sandbox.record(code)) if ".grad" in q["prompt"]]
        right = [next(c["text"] for c in q["choices"] if c["correct"]) for q in asked]
        self.assertEqual(right, ["[2.0, -4.0]", "[4.0, -8.0]"])
        self.assertIn("adds-up", [c["mistake"] for c in asked[1]["choices"]])

    def test_unusual_tensors_do_not_stop_the_recording(self):
        for line in ("torch.ones(2, dtype=torch.bfloat16)", "torch.eye(3).to_sparse()", "torch.tensor([])", "torch.tensor([1+2j]).conj()"):
            with self.subTest(line):
                self.assertIsNone(sandbox.record(f"import torch\na = {line}\nb = 1\n")["error"])

    def test_broken_slopes_are_not_asked(self):
        self.assertFalse(questions.fair_slope("nan"))
        self.assertTrue(questions.fair_slope("-2.0"))

    def test_a_tensor_is_drawn_like_an_array(self):
        code = "import torch\na = torch.tensor([[1, 2], [3, 4]])\nb = a[1]\nc = a.sum(dim=0)\n"
        steps = sandbox.record(code)["steps"]
        self.assertEqual(steps[3]["picks"], {"a": [2, 3]})
        self.assertEqual(steps[4]["axis"], {"name": "a", "axis": 0})
        last = steps[-1]
        self.assertEqual(last["heap"][str(last["frames"][-1]["vars"]["c"]["ref"])]["cells"], ["4", "6"])

    def test_checking(self):
        def check(line, want):
            code = f"import torch\ndef f(a):\n    return {line}"
            return sandbox.check(code, "f", [{"args": [[1.0, 2.0]], "expect": want}], "tensors")["results"][0]["ok"]
        self.assertTrue(check("a * 0.1", [0.1, 0.2]))
        self.assertTrue(check("a.sum()", 3))
        self.assertFalse(check("a.sum()", 4))
        self.assertFalse(check("a.numpy()", [1.0, 2.0]))        # a NumPy array is not a tensor
        self.assertFalse(check("a.reshape(2, 1)", [1.0, 2.0]))


class Shell(unittest.TestCase):
    def run_it(self, code, files=None):
        return sandbox.record_shell(code, files or {"a.txt": "hi\n"})

    def test_cd_is_remembered(self):
        steps = self.run_it("mkdir box\ncd box\npwd")["steps"]
        self.assertEqual(steps[-1]["folder"], "~/box")
        self.assertEqual(steps[-1]["output"], "/home/you/box\n")

    def test_a_moved_file_keeps_its_id(self):
        steps = self.run_it("mv a.txt b.txt")["steps"]
        self.assertEqual(steps[0]["files"][0]["id"], steps[1]["files"][0]["id"])
        self.assertEqual(shell.tell_story({"steps": steps})[1]["changed"], "a.txt is now b.txt.")

    def test_a_loop_is_one_step(self):
        steps = self.run_it("for n in 1 2\ndo\n  echo $n\ndone\nls")["steps"]
        self.assertEqual([s["line"] for s in steps], [1, 5, 5])

    def test_nothing_outside_the_box_can_be_reached(self):
        output = self.run_it("ls /home\nrm -rf ~\nls /home")["output"]
        self.assertEqual(output, "you\n")

    def test_trouble_is_reported(self):
        self.assertEqual(self.run_it("echo 'oops")["error"]["type"], "ShellSyntax")
        self.assertTrue(self.run_it("echo hi\nwhile true; do :; done")["stopped"])
        self.assertEqual(shell.check("# nothing", [{"files": {}, "want": {}}])["error"]["type"], "NoCommands")

    def test_no_question_about_a_failed_command(self):
        self.assertEqual(shell.make_questions(self.run_it("cat nope.txt")), [])

    def test_commands_never_run_without_the_box(self):
        with mock.patch.object(sandbox, "box", lambda: []):
            self.assertEqual(self.run_it("ls")["error"]["type"], "NoBox")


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
