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
| `engine/questions.py` | Makes questions, wrong answers and sentences |
| `engine/hints.py` | One explanation for each known mistake |
| `engine/brain.py` | Skill scores, reviews, what to play next |
| `engine/levels.py` | Loads the level folders |
| `engine/sandbox.py` | The locked box |
| `server.py` | Connects the browser to all of the above |
| `web/draw.js` | Draws the memory boxes and arrows |
| `web/world.js` | Draws the story picture for each level, plus Byte and the bug |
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

## Add your own level

Copy a folder in `levels/` and change its files:

| File | What goes in it |
|---|---|
| `level.json` | Chapter, title, story, `lesson` cards (the first choice is the right one), `meaning` of each line, tasks, clues, tests, and `swap` (other values to use) |
| `watch.py` | The program to watch and predict |
| `broken.py`, `fixed.py` | The Fix stage and its answer |
| `write.py`, `solution.py` | The Write stage and its answer |

Add a picture for it in `web/world.js`, in both `WORLDS` and `SAMPLES`.
Then run `python3 -m unittest`, which checks that your level can be won.

## Good to know

- Your progress is in `progress.db`. Delete that file to start again.
- In levels, the steps inside `__init__` are hidden to keep the story short. In
  "Try your own code" you see all of them.
- Recording stops after 600 steps, so use small examples.
- `input()` doesn't work here. Put the value in a variable.
