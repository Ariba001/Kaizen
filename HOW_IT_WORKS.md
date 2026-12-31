# Kaizen: how it works

Start the game:

    python3 server.py

Your browser opens at http://localhost:8000. Press Ctrl+C in the terminal to stop.

## The one idea

Run the code for real, save a snapshot before every line, and play the
snapshots back like a film. The answer to "what happens next?" is always in the
next snapshot, so no AI is needed.

## What happens when you press Play

1. `web/app.js` asks the server to record some code.
2. `server.py` passes it to `engine/sandbox.py`, which starts a locked box with
   no internet, no access to your home folder, and a 5 second limit.
3. Inside the box, `engine/recorder.py` runs the code and saves each step.
4. `engine/questions.py` turns the steps into sentences and questions.
5. `engine/brain.py` picks the questions that suit you.
6. `web/draw.js` draws the steps, one after another.

## The Linux levels

They use the same idea. The only change is what a snapshot holds:

| | Python | Linux |
|---|---|---|
| One step is | one line of code | one command |
| A snapshot holds | your variables | your folders, your files, and where you are |
| Recorded by | `recorder.py` | `shell_recorder.py` |
| Questions made by | `questions.py` | `shell.py` |
| Picture drawn by | `draw.js` and `world.js` | `files.js` |

The commands are real. `rm` really deletes, but only inside the locked box,
which has its own pretend home folder (`/home/you`) and is thrown away after
every run. The box needs a program called `bwrap`. If it's missing, the Linux
levels refuse to run, because a real `rm` must never get near your real files.
To install it: `sudo apt install bubblewrap`.

## The NumPy levels

These need extra libraries. Run `./setup_libs.sh` once. It puts them in `libs/`
(about 3 GB) and changes nothing else. Delete that folder to remove them.

The recorder also notes what the next line will do to an array, so the picture
can show it: which cells it picks, which arrays stretch, and which way an axis
goes. To find the picked cells it uses a trick: it makes a second array holding
0, 1, 2, 3... and slices that one in the same way. The numbers that come out are
the cells that were picked. All of this is in `engine/arrays.py`.

## The pandas levels

These work like the NumPy levels, but with tables. Before each line, the recorder
notes three things: which cells the line picks, which group each row is in, and
which rows of two tables belong together. The picture lights up the picked cells
and gives each group, or each pair of matching rows, its own colour. A hole in the
data (NaN) is always red. All of this is in `engine/tables.py`.

## The Matplotlib levels

Here the picture is the real chart. After each line, `engine/charts.py` checks
whether the chart changed. If it did, it saves a picture of it and reads plain
facts from it, such as the points of each line and the words in the title. The
browser shows the picture and puts a blue frame around what is new. The questions
and the tests use only the facts, so your colours and extras are never marked wrong.

Charts are made a little wider and lower than normal, to fit beside the code.

## The maths levels

Each maths level has its own picture in `web/maths.js`: arrows, turning shapes, a
ball on a hill, a chain of machines, 100 robots, or dots around their average.
The picture reads the variables by name, such as `x` and `slope`, so keep the
names if you change a level.

The wrong answers come from `engine/slips.py`. It works out what you would get
with one small mistake, such as minus instead of plus. It has its own tiny
calculator, so it never runs your code outside the box.

## The machine learning levels

Models you make by hand, such as `weight * size + bias`, are drawn from their
numbers. A scikit-learn model is asked what it would say at 121 places, and the
answers become its line. That happens in `engine/models.py`, and `web/models.js`
draws all of it.

Some results can't be worked out in your head, such as a score on test data. The
game never asks about those. The list is called `TOO_HARD` in `engine/questions.py`.

The levels from Section 2 (the tools) and Section 3 (the ideas) take turns, so you
meet each idea before the tool that does it for you.

## The PyTorch and deep learning levels

A PyTorch tensor is an array that can also remember its slope, in `.grad`. The
recorder turns every tensor into a normal array, and adds the slope. That's why the
array pictures and most questions work for tensors too. All of this is in
`engine/tensors.py`.

`web/networks.js` draws the networks. A wire is as thick as its weight. Green
says yes, and red says no. The orange labels are the slopes on their way back.

After `backward()` the game asks about the slope. If an old slope was still there, one
wrong answer is what you get when you forget that slopes pile up, because that's the
most common PyTorch mistake. After a step, one wrong answer is the step in the wrong
direction.

## The five stages

1. **Learn:** Byte explains one idea at a time, and you run each one.
2. **Watch:** the whole program, with every line explained in plain words.
3. **Predict:** a bug battle. The numbers change, and you say what happens next.
4. **Fix:** repair a broken program.
5. **Write:** write your own, with clues if you want them.

The story picture is not a video. `world.js` draws it from the program's real
variables, so if you see the monster shrink, `size` really did get smaller.

## The files, in a good order to read them

| File | Its job |
|---|---|
| `engine/recorder.py` | Runs code and takes snapshots |
| `engine/arrays.py` | Describes NumPy arrays, and what a line does to them |
| `engine/tables.py` | Describes pandas tables, and what a line does to them |
| `engine/charts.py` | Takes a picture of a chart and reads facts from it |
| `engine/chart_questions.py` | Asks what the next line will do to a chart |
| `engine/slips.py` | Works out what one small mistake in a sum would give |
| `engine/models.py` | Asks a scikit-learn model for its line |
| `engine/tensors.py` | Describes PyTorch tensors and their slopes |
| `engine/questions.py` | Makes questions, wrong answers and sentences |
| `engine/shell_recorder.py` | Runs Linux commands and takes snapshots of the folders |
| `engine/shell.py` | Questions, sentences and checks for Linux commands |
| `engine/toolbox.py` | Lists the commands or functions in each stage, and what it asks |
| `engine/hints.py` | One explanation for each known mistake |
| `engine/brain.py` | Skill scores, reviews, what to play next |
| `engine/levels.py` | Loads the level folders |
| `engine/sandbox.py` | The locked box |
| `server.py` | Connects the browser to all of the above |
| `web/draw.js` | Draws the memory boxes and arrows |
| `web/world.js` | Draws the story picture for each level, plus Byte and the bug |
| `web/arrays.js` | Draws NumPy arrays as coloured cells |
| `web/tables.js` | Draws pandas tables |
| `web/charts.js` | Shows the chart that Matplotlib drew |
| `web/maths.js` | Draws the maths pictures |
| `web/models.js` | Draws models, neighbours and the report card |
| `web/learners.js` | Draws trees, crowds, groups, streets and pipelines |
| `web/networks.js` | Draws neurons, networks and the slopes flowing back |
| `web/files.js` | Draws the folder map and the files for the Linux levels |
| `web/outline.js` | The list on the left: chapters, levels and the ideas they teach |
| `web/app.js` | Screens, buttons and keys |
| `web/style.css` | Colours and layout |
| `tests/test_game.py` | Checks that all of it is right |

## How it adapts to you

- **Score:** each skill has a score from 0 to 100. Getting a hard question right
  moves it a lot, and an easy one barely moves it.
- **Questions:** it prefers ones you have about a 70% chance of getting right.
- **Reviews:** a skill comes back after 1 day, then 3, 7, 14 and 30. A wrong
  answer brings it back in 10 minutes.
- **Stepping back:** three wrong out of your last four in a skill sends you to
  a simpler skill it is built on.

It adapts to you, but it does not write new lessons.

## The website demo

https://ariba001.github.io/Kaizen/ is a copy of the game that needs no server.

- `demo/build.py` plays every level once, with every set of values, and saves the
  recordings in `site/`. So Learn, Watch and Predict only show saved recordings.
- `demo/demo.js` does the job of `server.py`. It keeps your score in the browser.
- `demo/worker.js` and `demo/in_browser.py` run the code you write. They use Pyodide,
  which is Python for browsers. It's downloaded the first time you need it.

Linux commands and PyTorch can't run in a browser, so Fix and Write for those levels
only work in the full game. If you change a rule in `engine/brain.py`, change it in
`demo/demo.js` too. To update the website, run `./demo/publish.sh`.

## Add your own level

Copy a folder in `levels/` and change its files:

| File | What goes in it |
|---|---|
| `level.json` | Chapter, title, story, `lesson` cards (the first choice is the right one), `meaning` of each line, tasks, clues, tests, and `swap` (other values to use) |
| `watch.py` | The program to watch and predict |
| `broken.py`, `fixed.py` | The Fix stage and its answer |
| `write.py`, `solution.py` | The Write stage and its answer |

Add a picture for it in `web/world.js`, in both `WORLDS` and `SAMPLES`.

A NumPy level has `"data": "arrays"`, which turns the lists in its tests into arrays.
Its small picture goes in `ARRAY_SAMPLES` in `web/arrays.js`. A pandas level has
`"data": "tables"`. Its tests write a table as `{"column": [values]}` and a single
column as `{"series": {"label": value}}`, and its small picture goes in
`TABLE_SAMPLES` in `web/tables.js`. A PyTorch level has `"data": "tensors"`, which
turns the lists in its tests into tensors. Write `1.0`, not `1`, because PyTorch can't
learn with whole numbers. A Matplotlib level has `"data": "charts"`. Its
tests list only the parts to check, one entry per chart, such as
`[{"title": "Tea", "lines": [[[1, 2], [3, 5]]]}]`, and its small picture goes in
`CHART_SAMPLES` in `web/charts.js`. A new chapter must
be added to `SECTIONS` in `engine/levels.py`.

A Linux level has `"language": "shell"`, its programs end in `.sh`, and each line
is one command. `level.json` also has `files` (what the home folder starts with;
a name ending in `/` is a folder). Each test has `files` to start with and what it
should `want` at the end: `files`, `folder`, `prints` or `modes` (permissions).
Its small picture goes in `FOLDER_SAMPLES` in `web/files.js`.

Then run `python3 -m unittest`, which checks that your level can be won.

## Good to know

- Your progress is in `progress.db`. Delete that file to start again.
- In levels, the steps inside `__init__` are hidden to keep the story short. In
  "Try your own code" you see all of them.
- Recording stops after 600 steps, so use small examples.
- `input()` doesn't work here. Put the value in a variable.
- Linux commands get 3 seconds, and there is no internet. Programs that wait for
  keys, like `nano` and `top`, don't work.
