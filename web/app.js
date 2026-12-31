// THE APP: decides which screen to show and reacts to clicks.
// All the thinking (running code, questions, scores) happens in server.py.

const app = document.getElementById("app");
const SPEEDS = { Slow: 1600, Normal: 900, Fast: 350 };
const STAGE_NAMES = { learn: "Learn", watch: "Watch", predict: "Predict", fix: "Fix", write: "Write" };
let leaveScreen = () => {}; // stops timers and key presses of the old screen

async function api(action, data = {}) {
  if (window.demoApi) return demoApi(action, data); // the website demo has no server, see demo/
  let response;
  try {
    response = await fetch(`/api/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
  } catch {
    throw new Error("The game server isn't running. Start it with: python3 server.py");
  }
  const result = await response.json();
  if (!response.ok) throw new Error(result.problem);
  return result;
}

function showScore(xp, combo) {
  if (xp != null) document.getElementById("xp").textContent = xp;
  if (combo != null) {
    document.getElementById("combo").textContent = combo > 1 ? `${combo} in a row ·` : "";
  }
}

async function refreshScore() {
  const home = await api("home");
  showOutline(home.levels);
  showScore(home.xp, home.combo);
}

// ---------- small sounds, made by the browser itself ----------

const soundButton = document.getElementById("sound");
let soundOn = localStorage.getItem("sound") !== "off", audio = null;
const labelSound = () => { soundButton.textContent = soundOn ? "Sound on" : "Sound off"; };
labelSound();
soundButton.addEventListener("click", () => {
  soundOn = !soundOn;
  localStorage.setItem("sound", soundOn ? "on" : "off");
  labelSound();
});

function beep(...notes) {
  if (!soundOn) return;
  audio ??= new AudioContext();
  notes.forEach((pitch, i) => {
    const tone = audio.createOscillator(), volume = audio.createGain();
    const from = audio.currentTime + i * 0.1;
    tone.type = "triangle";
    tone.frequency.value = pitch;
    volume.gain.setValueAtTime(0.12, from);
    volume.gain.exponentialRampToValueAtTime(0.001, from + 0.16);
    tone.connect(volume).connect(audio.destination);
    tone.start(from);
    tone.stop(from + 0.17);
  });
}
const goodSound = () => beep(523, 659, 784);
const badSound = () => beep(220, 175);

// Put drawn art (made by world.js, never by the player) into the page.
function art(className, svg) {
  const node = el("div", { class: className });
  node.innerHTML = svg;
  return node;
}

// ---------- the player: code on the left, picture on the right ----------

function makePlayer(place, recording, { quiz = false, world = null, onEnd = () => {} } = {}) {
  const { steps, code, stories, questions, pointers, error, meaning } = recording;
  let at = 0, drawn = null, timer = null, speed = SPEEDS.Normal;
  let waiting = [...questions], asking = null, score = 0, ended = false;

  const lines = code.replace(/\n+$/, "").split("\n").map((text, i) =>
    el("div", { "data-line": i + 1 }, text || " "));
  const printed = el("pre");
  const scene = el("div", { class: "scene" });
  const isShell = Boolean(steps[0].files); // Linux: show folders instead of variables
  const showRules = /chmod|ls -\w*l/.test(code);
  const picture = world || isShell || recording.images?.length || usesArrays(steps) || usesTables(steps) ? el("div", { class: "world" }) : null;
  if (picture) setUpPicture(picture, world, recording);
  const bug = quiz ? art("bug", bugArt(questions.length, questions.length)) : null;
  const below = el("div", { class: "panel wide", "aria-live": "polite" });
  place.replaceChildren(el("div", { class: "player" },
    el("div", {},
      el("div", { class: "code" }, ...lines),
      el("div", { class: "printed" }, el("p", { class: "soft" }, isShell ? "The terminal" : "What the program prints"), printed)),
    el("div", {}, picture, el("p", { class: "label" }, isShell ? "What the files say" : "What the computer remembers"), scene), below));

  // The parts below the picture
  const changed = el("p", { class: "soft" });
  const coming = el("p", { class: "story" });
  const talk = el("div", { class: "talk" }, quiz ? bug : art("byte", byteArt()), el("div", {}, changed, coming));
  const back = el("button", { onclick: () => { pause(); go(at - 1); } }, "Back");
  const play = el("button", { class: "main", onclick: () => (timer ? pause() : start()) }, "Play");
  const forward = el("button", { onclick: () => { pause(); go(at + 1); } }, "Next step");
  const slider = el("input", {
    type: "range", min: 0, max: steps.length - 1, value: 0, "aria-label": "Step",
    oninput: () => { pause(); go(Number(slider.value)); },
  });
  const speeds = el("select", { "aria-label": "Speed", onchange: () => {
    speed = SPEEDS[speeds.value];
    if (timer) { pause(); start(); }
  } }, ...Object.keys(SPEEDS).map((s) => el("option", { selected: s === "Normal" }, s)));

  function go(to) {
    at = Math.max(0, Math.min(steps.length - 1, to));
    const step = steps[at];
    const last = at === steps.length - 1;
    if (isShell) drawFiles(scene, step, drawn, showRules);
    else drawStep(scene, step, drawn, pointers, Boolean(MATHS[world]));
    if (picture) worldFromStep(picture, world, step);
    drawn = step;
    lines.forEach((line, i) => {
      line.classList.toggle("now", i + 1 === step.line && step.event !== "call");
      line.classList.toggle("broken", last && error?.line === i + 1);
    });
    printed.textContent = step.screen ?? step.output;
    printed.scrollTop = printed.scrollHeight; // the newest line is at the bottom
    // Keep the running line visible above the panel that sticks to the bottom.
    const line = lines[step.line - 1];
    if (line && getComputedStyle(below).position === "sticky") {
      line.style.scrollMarginBottom = `${below.offsetHeight + 24}px`;
      line.scrollIntoView({ block: "nearest" });
    }
    changed.textContent = stories[at].changed;
    coming.textContent = last && recording.stopped ? "Stopped here: the code runs for too long to show it all."
      : last && error ? `${error.type}: ${error.message}. ${error.hint}`
      : step.event === "line" && meaning[step.line - 1] ? `Line ${step.line}: ${meaning[step.line - 1]}` : stories[at].next;
    slider.value = at;
    back.disabled = at === 0;
    forward.disabled = last;
    if (last) {
      pause();
      if (!asking) end(); // while a question is open, "Keep going" ends it instead
    }
  }

  function end() {
    if (ended) return;
    ended = true;
    onEnd(score, questions.length);
  }

  function tick() {
    if (quiz && waiting.length && waiting[0].step === at) return ask(waiting.shift());
    if (at >= steps.length - 1) {
      pause();
      return end();
    }
    go(at + 1);
  }

  function start() {
    if (!quiz && at === steps.length - 1) { drawn = null; go(0); }
    play.textContent = "Pause";
    timer = setInterval(tick, speed);
  }

  function pause() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
  }

  function ask(question) {
    pause();
    asking = { question, buttons: [], next: null };
    asking.buttons = question.choices.map((choice, i) =>
      el("button", { onclick: () => reply(i) }, `${i + 1}${choice.text.includes("\n") ? "\n" : "  "}${choice.text}`));
    const number = questions.length - waiting.length;
    below.replaceChildren(el("div", { class: "talk" }, bug, el("div", { class: "grow" },
      el("p", { class: "soft" }, `Question ${number} of ${questions.length}. Line ${question.line} is about to run.`),
      el("h2", {}, question.prompt),
      el("div", { class: `choices${question.choices.some((c) => c.text.includes("\n")) ? " tall" : ""}` }, ...asking.buttons))));
  }

  async function reply(i) {
    if (!asking || asking.done) return;
    asking.done = true;
    const { question, buttons } = asking;
    const choice = question.choices[i];
    buttons.forEach((button, k) => {
      button.disabled = true;
      if (question.choices[k].correct) button.classList.add("right");
      else if (k === i) button.classList.add("wrong");
    });
    if (choice.correct) score += 1;
    (choice.correct ? goodSound : badSound)();
    bug.innerHTML = bugArt(questions.length - score, questions.length);
    if (!calm.matches) {
      bug.animate(choice.correct
        ? [{ transform: "none" }, { transform: "translateX(-14px) rotate(-14deg)" }, { transform: "translateX(12px) rotate(10deg)" }, { transform: "none" }]
        : [{ transform: "none" }, { transform: "translateY(-16px)" }, { transform: "none" }, { transform: "translateY(-9px)" }, { transform: "none" }], 450);
    }
    go(question.reveal); // show what really happens
    // Did that jump over a function call with more questions inside? Then rewind.
    const rewind = waiting.some((q) => q.step < question.reveal);
    const note = el("p");
    const next = el("button", { class: "main", onclick: () => {
      asking = null;
      below.replaceChildren(talk);
      talk.prepend(bug);
      if (rewind) go(question.step);
      start();
      tick();
    } }, rewind ? "See how it got there" : "Keep going");
    below.querySelector(".grow").append(note, next);
    next.focus();
    try {
      const result = await api("answer", {
        skill: question.skill, difficulty: question.difficulty,
        correct: choice.correct, mistake: choice.mistake });
      note.append(el("span", { class: choice.correct ? "good" : "bad" },
        choice.correct ? `Hit! +${result.xp} XP. ` : "The bug dodged. "),
        choice.correct ? "" : result.hint || "");
      showScore(result.total_xp, result.combo);
    } catch (problem) {
      note.textContent = problem.message;
    }
  }

  function keys(event) {
    if (event.target.matches("textarea, input, select")) return;
    if (asking && !asking.done && event.key >= "1" && event.key <= String(asking.buttons.length)) {
      reply(Number(event.key) - 1);
    } else if (!quiz && event.key === "ArrowRight") { pause(); go(at + 1); }
    else if (!quiz && event.key === "ArrowLeft") { pause(); go(at - 1); }
  }
  const redraw = () => drawArrows(scene);
  document.addEventListener("keydown", keys);
  window.addEventListener("resize", redraw);

  if (quiz) below.append(talk);
  else below.append(talk, el("div", { class: "row controls" }, back, play, forward, slider, speeds));
  go(0);
  if (quiz) start();
  return () => {
    pause();
    document.removeEventListener("keydown", keys);
    window.removeEventListener("resize", redraw);
  };
}

// Show a recording, or explain why there is nothing to show.
function showRecording(place, recording, options) {
  if (!place.isConnected) return; // the player already moved to another screen
  leaveScreen();
  leaveScreen = () => {};
  if (!recording.steps.length) {
    const e = recording.error;
    place.replaceChildren(el("div", { class: "panel" },
      el("p", { class: "bad" }, `${e.type}${e.line ? ` on line ${e.line}` : ""}: ${e.message}`),
      el("p", {}, e.hint)));
  } else if (options?.quiz && !recording.questions.length) {
    place.replaceChildren(el("p", { class: "panel" },
      recording.steps[0].files ? "There's nothing to predict yet. Add some commands that print or change something."
        : "There's nothing to predict in this code yet. Add some variables that change, a loop or a condition."));
  } else {
    leaveScreen = makePlayer(place, recording, options);
  }
}

// ---------- the code editor ----------

function makeEditor(code, label) {
  const area = el("textarea", { spellcheck: "false", autocapitalize: "off", "aria-label": label });
  area.value = code;
  let escaped = false; // press Escape, then Tab, to leave the editor by keyboard
  area.addEventListener("keydown", (event) => {
    const line = area.value.slice(0, area.selectionStart).split("\n").at(-1);
    let insert = null;
    if (event.key === "Tab" && !event.shiftKey && !escaped) insert = "    ";
    if (event.key === "Enter") insert = "\n" + line.match(/^ */)[0] + (line.trimEnd().endsWith(":") ? "    " : "");
    escaped = event.key === "Escape";
    if (insert === null) return;
    event.preventDefault();
    area.setRangeText(insert, area.selectionStart, area.selectionEnd, "end");
    area.dispatchEvent(new Event("input"));
  });
  return area;
}

// ---------- screens ----------

async function homeScreen() {
  const address = location.hash;
  const home = await api("home");
  if (location.hash !== address) return;
  showScore(home.xp, home.combo);
  const isNew = home.levels.every((lv) => !lv.done.length);
  const next = home.levels.find((lv) => lv.id === home.next.level);
  const sectionOf = (chapter) => home.levels.find((lv) => lv.chapter === chapter)?.section;
  // Two sections can take turns in the level order, so keep each section's chapters together.
  const sections = [...new Set(home.levels.map((lv) => lv.section))];
  const chapters = [...new Set(home.levels.map((lv) => lv.chapter))]
    .sort((a, b) => sections.indexOf(sectionOf(a)) - sections.indexOf(sectionOf(b)));
  app.replaceChildren(el("div", { class: "stack" },
    el("section", { class: "next" },
      el("div", {},
        el("p", {}, isNew ? "New here? Byte the robot explains each idea first. Then you play with it." : home.next.reason),
        el("h1", {}, `${next.title}: ${STAGE_NAMES[home.next.stage]}`)),
      el("button", { class: "main", onclick: () => {
        location.hash = `#/level/${next.id}/${home.next.stage}`;
      } }, "Play")),
    el("div", { class: isNew ? "" : "home" },
      el("div", { class: "stack" }, ...chapters.map((chapter, n, all) => el("section", { class: "chapter" },
        sectionOf(chapter) !== sectionOf(all[n - 1]) ? el("p", { class: "section" }, sectionOf(chapter)) : null,
        el("h2", {}, chapter), el("ol", { class: "levels" }, ...home.levels.map((lv, i) => lv.chapter !== chapter ? null :
        el("li", {}, el("a", { href: `#/level/${lv.id}/learn` },
          thumbnail(lv.id),
          el("span", {}, el("strong", {}, `${i + 1}. ${lv.title}`), el("br"), el("span", { class: "soft" }, lv.skill)),
          el("span", { class: "pips", role: "img", "aria-label": `${lv.done.length} of ${home.stages.length} stages done` },
            ...home.stages.map((s) => el("i", { class: lv.done.includes(s) ? "done" : "", title: STAGE_NAMES[s] })))))))))),
      isNew ? null : el("aside", { class: "panel" },
        el("h2", {}, "Your skills"),
        ...home.skills.map((s) => el("div", { class: "skill" },
          el("span", {}, s.name), el("span", { class: "soft" }, s.seen ? String(s.score) : "not tried"),
          meter(s.seen ? s.score : 0))),
        home.habit ? el("div", { class: "stack", style: "margin-top:20px" },
          el("h2", {}, "Watch out for"), el("p", {}, home.habit)) : null))));
}

function thumbnail(id) {
  const holder = el("span", { class: "thumb", "aria-hidden": "true" });
  worldSample(holder, id);
  return holder;
}

function meter(score) {
  const bar = el("i");
  bar.style.width = `${score}%`;
  return el("span", { class: "meter" }, bar);
}

// "What's in this part": the commands or functions it uses, and what it asks.
function partList(level, stage) {
  const { tools, asks } = level.parts[stage];
  const isShell = level.language === "shell", tests = stage === "fix" || stage === "write";
  const askList = el("ol");
  const askBox = el("div", {}, el("h3", {}, tests ? "What the tests check" : "What you'll be asked"), askList);
  const showAsks = (list) => {
    askList.replaceChildren(...list.map((text) => el("li", {}, text)));
    askBox.hidden = !list.length;
  };
  showAsks(asks);
  const things = isShell ? "Commands" : "Functions and keywords";
  const box = el("details", { class: "panel part", open: localStorage.getItem("part") !== "closed" },
    el("summary", {}, "What's in this part"),
    el("div", { class: "part-lists" },
      el("div", {}, el("h3", {}, stage === "write" ? `${things} from this level` : things),
        tools.length ? el("dl", {}, ...tools.map(({ name, does }) => el("div", {}, el("dt", {}, name), el("dd", {}, does))))
          : el("p", {}, "None. This part only uses variables and values.")),
      askBox));
  box.addEventListener("toggle", () => localStorage.setItem("part", box.open ? "open" : "closed"));
  return { box, showAsks };
}

async function levelScreen(id, stage, idea) {
  const address = location.hash;
  const level = await api("level", { level: id });
  if (location.hash !== address) return;
  const place = el("div", { class: "stack" });
  const part = partList(level, stage);
  const goTo = (s) => { location.hash = `#/level/${id}/${s}`; };
  app.replaceChildren(el("div", { class: "stack" },
    el("div", {}, el("h1", {}, level.title), el("p", {}, level.story)),
    el("nav", { class: "tabs", "aria-label": "Stages" }, ...Object.entries(STAGE_NAMES).map(([s, name]) =>
      el("a", { href: `#/level/${id}/${s}`, "aria-current": s === stage ? "page" : null },
        name + (level.done.includes(s) ? " ✓" : "")))),
    part.box, place));

  if (stage === "learn") {
    learnStage(place, level, goTo, idea);
  } else if (stage === "watch") {
    const player = el("div"), end = el("div", { class: "row" });
    place.append(el("p", { class: "idea" }, "Here is the whole program. Press Play, or use Next step to go at your own speed."), player, end);
    showRecording(player, await api("record", { level: id }), {
      world: id,
      onEnd: async () => {
        end.replaceChildren(el("button", { class: "main", onclick: () => goTo("predict") }, "Fight the bug"));
        await api("finish", { level: id, stage });
        refreshScore();
      },
    });
  } else if (stage === "predict") {
    const player = el("div"), end = el("div");
    place.append(el("p", { class: "idea" }, "A bug got into the program, and some values have changed. Each right prediction hits it."), player, end);
    const round = async () => {
      end.replaceChildren();
      const recording = await api("record", { level: id, fresh: true, quiz: true });
      part.showAsks(recording.questions.map((q) => `Line ${q.line}: ${q.prompt}`)); // new ones every round
      showRecording(player, recording, {
        quiz: true, world: id,
        onEnd: async (score, total) => {
          const passed = score / total >= 0.6;
          end.replaceChildren(el("div", { class: "panel stack" },
            el("h2", {}, `${passed ? "Bug squashed!" : "The bug got away."} You got ${score} of ${total}`),
            el("p", {}, passed ? "The values change every round, so you can play it again."
              : "Hit it with 60% of your predictions to win. The next round has new values."),
            el("div", { class: "row" },
              el("button", { class: passed ? "" : "main", onclick: round }, "Play another round"),
              passed ? el("button", { class: "main", onclick: () => goTo("fix") }, "Go to Fix") : null)));
          end.scrollIntoView({ block: "nearest" });
          if (passed) await api("finish", { level: id, stage });
          refreshScore();
        },
      });
    };
    await round();
  } else {
    codingStage(place, level, stage, goTo);
  }
}

// Learn: one idea at a time. Read it, run it, answer one small question.
async function learnStage(place, level, goTo, idea) {
  let run = 0; // goes up when the card changes, so an old animation stops
  leaveScreen = () => { run = -1; };

  async function card(n) {
    const mine = ++run;
    const lesson = level.lesson[n], isLast = n === level.lesson.length - 1;
    const recording = await api("record", { level: level.id, card: n });
    if (run !== mine) return;
    // Keep the address and the list on the left in step with this card.
    history.replaceState(null, "", `#/level/${level.id}/learn/${n + 1}`);
    markOutline(level.id, n + 1);
    if (!recording.steps.length) return showRecording(place, recording);
    const picture = el("div", { class: "world" });
    const lines = lesson.code.split("\n").map((t, i) => el("div", { "data-line": i + 1 }, t || " "));
    const news = el("p", { class: "story" }, "Press Run it and watch the picture.");
    const output = el("pre");
    const question = el("div", { class: "stack" });
    const go = el("button", { class: "main", onclick: play }, "Run it");
    place.replaceChildren(
      el("div", { class: "panel talk" }, art("byte", byteArt()), el("div", {},
        el("p", { class: "soft" }, `Idea ${n + 1} of ${level.lesson.length}`),
        el("h2", {}, lesson.title), el("p", {}, lesson.say))),
      el("div", { class: "lesson" },
        el("div", { class: "stack" }, el("div", { class: "code" }, ...lines), el("div", {}, go), output),
        el("div", {}, picture, news)),
      question);
    setUpPicture(picture, level.id, recording);
    worldFromStep(picture, level.id, recording.steps[0]);

    async function play() {
      go.disabled = true;
      picture.drawn = false;
      for (const [i, step] of recording.steps.entries()) {
        worldFromStep(picture, level.id, step);
        lines.forEach((line, k) => line.classList.toggle("now", step.event === "line" && k + 1 === step.line));
        output.textContent = step.screen ?? step.output;
        const finished = i === recording.steps.length - 1;
        if (recording.stories[i].changed && i) news.textContent = recording.stories[i].changed;
        else if (step.event === "line") news.textContent = `Running line ${step.line}.`;
        if (finished) break;
        await new Promise((done) => setTimeout(done, 1200));
        if (run !== mine) return;
      }
      go.disabled = false;
      go.textContent = "Run it again";
      if (!question.children.length) ask();
    }

    function ask() {
      const note = el("p", { "aria-live": "polite" });
      const choices = lesson.choices.map((text, i) => ({ text, right: i === 0 })).sort(() => Math.random() - 0.5);
      const buttons = choices.map((choice) => el("button", { onclick: (event) => {
        if (!choice.right) {
          badSound();
          event.target.disabled = true;
          event.target.classList.add("wrong");
          note.textContent = "Not that one. Look at the picture, or run it again.";
          return;
        }
        goodSound();
        event.target.classList.add("right");
        buttons.forEach((b) => { b.disabled = true; });
        const next = el("button", { class: "main", onclick: async () => {
          if (!isLast) return card(n + 1);
          await api("finish", { level: level.id, stage: "learn" });
          refreshScore();
          goTo("watch");
        } }, isLast ? "See the whole program" : "Next idea");
        note.replaceChildren(el("span", { class: "good" }, "Yes! "), lesson.why);
        note.after(el("div", {}, next));
        next.focus();
      } }, choice.text));
      question.replaceChildren(el("div", { class: "panel" }, el("h2", {}, lesson.ask),
        el("div", { class: "choices" }, ...buttons), note));
      question.scrollIntoView({ block: "nearest", behavior: calm.matches ? "auto" : "smooth" });
    }
  }
  await card(level.lesson[idea - 1] ? idea - 1 : 0);
}

function codingStage(place, level, stage, goTo) {
  const { task, code, clues } = level[stage];
  const draft = `draft:${level.id}:${stage}`;
  const editor = makeEditor(localStorage.getItem(draft) ?? code, "Your code");
  editor.addEventListener("input", () => localStorage.setItem(draft, editor.value));
  const result = el("div", { class: "stack", "aria-live": "polite" }), player = el("div");
  let tries = 0;

  const test = el("button", { class: "main", onclick: run }, "Run the tests");
  const reset = el("button", { onclick: () => {
    editor.value = code;
    localStorage.removeItem(draft);
  } }, "Start over");
  const reveal = el("button", { hidden: true, onclick: async () => {
    const answer = await api("solution", { level: level.id, stage });
    player.replaceChildren(el("div", { class: "panel stack" }, el("h2", {}, "One way to do it"),
      el("div", { class: "code" }, ...answer.code.trimEnd().split("\n").map((t, i) =>
        el("div", { "data-line": i + 1 }, t || " ")))));
  } }, "Show a solution");
  const given = el("ol", { class: "clues" });
  const clue = el("button", { onclick: () => {
    given.append(el("li", {}, clues[given.children.length]));
    clue.disabled = given.children.length === clues.length;
  } }, "Give me a clue");
  place.append(
    el("div", { class: "panel talk" }, art("byte", byteArt()), el("div", {},
      el("h2", {}, stage === "fix" ? "Something is broken" : "Your turn to write it"), el("p", {}, task), given)),
    editor, el("div", { class: "row" }, test, clue, reset, reveal), result, player);

  async function run() {
    test.disabled = true;
    leaveScreen();
    leaveScreen = () => {};
    player.replaceChildren();
    try {
      const r = await api("check", { level: level.id, stage, code: editor.value });
      result.replaceChildren(...describe(r));
      (r.passed ? goodSound : badSound)();
      if (r.passed) refreshScore();
      else reveal.hidden = ++tries < 3;
    } catch (problem) {
      result.replaceChildren(el("p", { class: "panel bad" }, problem.message));
    }
    test.disabled = false;
  }

  function describe(r) {
    if (r.error) {
      return [el("div", { class: "panel" },
        el("p", { class: "bad" }, `${r.error.type}${r.error.line ? ` on line ${r.error.line}` : ""}: ${r.error.message}`),
        el("p", {}, r.error.hint))];
    }
    const table = el("table", { class: "tests" },
      el("tr", {}, ...(level.language === "shell" ? ["Starts with", "Should end with", "Yours", ""] : ["Input", "Expected", "Yours", ""]).map((t) => el("th", {}, t))),
      ...r.results.map((row) => el("tr", {},
        el("td", {}, row.args.join(", ")), el("td", {}, row.expected),
        el("td", {}, row.error ? row.error.type : row.got, row.image ? chartImage(row.image, "Your chart") : null),
        el("td", { class: row.ok ? "good" : "bad" }, row.ok ? "Pass" : "Fail"))));
    if (r.passed) {
      const next = stage === "fix"
        ? el("button", { class: "main", onclick: () => goTo("write") }, "Go to Write")
        : el("button", { class: "main", onclick: () => { location.hash = "#/"; } }, "Back to the levels");
      return [el("div", { class: "panel stack" },
        el("h2", { class: "good" }, `Every test passes${r.xp ? `, +${r.xp} XP` : ""}`), table, el("div", {}, next))];
    }
    const failed = r.results.find((row) => !row.ok);
    return [el("div", { class: "panel stack" }, el("p", {}, failed.hint), table,
      el("div", {}, el("button", { class: "main", onclick: async () => {
        showRecording(player, await api("record", r.rerun));
        player.scrollIntoView({ behavior: calm.matches ? "auto" : "smooth" });
      } }, "Watch it run")))];
  }
}

async function labScreen() {
  const languages = { python: "Python", shell: "Linux commands" };
  const examples = {
    shell: "ls\nmkdir backup\ncp notes.txt backup\nsort notes.txt | uniq -c\n",
    python: "numbers = [4, 8, 1]\nbest = numbers[0]\nfor n in numbers:\n    if n > best:\n        best = n\nprint(best)\n",
  };
  let language = languages[localStorage.getItem("lab")] ? localStorage.getItem("lab") : "python";
  const draft = () => (language === "python" ? "draft:lab" : `draft:lab:${language}`);
  const load = () => localStorage.getItem(draft()) ?? examples[language];
  const editor = makeEditor(load(), "Your code");
  editor.addEventListener("input", () => localStorage.setItem(draft(), editor.value));
  const choose = el("select", { "aria-label": "Language", onchange: () => {
    language = choose.value;
    localStorage.setItem("lab", language);
    editor.value = load();
    leaveScreen();
    leaveScreen = () => {};
    player.replaceChildren();
  } }, ...Object.entries(languages).map(([value, name]) => el("option", { value, selected: value === language }, name)));
  const player = el("div");
  const run = (quiz) => async () => {
    showRecording(player, await api("record", { code: editor.value, language, quiz }), {
      quiz,
      onEnd: (score, total) => quiz && player.append(
        el("p", { class: "panel", style: "margin-top:16px" }, `You got ${score} of ${total}.`)),
    });
    player.scrollIntoView({ block: "nearest" });
  };
  app.replaceChildren(el("div", { class: "stack" },
    el("div", {}, el("h1", {}, "Try your own code"),
      el("p", {}, "Write some Python or some Linux commands. Watch them run, or get quizzed on them. Linux commands run in a pretend home folder, so your real files are safe.")),
    editor,
    el("div", { class: "row" }, choose,
      el("button", { class: "main", onclick: run(false) }, "Watch it run"),
      el("button", { onclick: run(true) }, "Quiz me on it")),
    player));
}

// ---------- choosing the screen from the address ----------

async function route() {
  leaveScreen();
  leaveScreen = () => {};
  const [, screen, id, stage, idea] = location.hash.split("/");
  window.scrollTo(0, 0);
  markOutline(screen === "level" ? id : null);
  if (screen === "level") await levelScreen(id, STAGE_NAMES[stage] ? stage : "learn", Number(idea));
  else if (screen === "lab") await labScreen();
  else await homeScreen();
}

function showProblem(problem) {
  app.replaceChildren(el("div", { class: "panel stack" }, el("p", {}, problem.message),
    el("div", {}, el("button", { onclick: () => location.reload() }, "Try again"))));
}
window.addEventListener("unhandledrejection", (event) => showProblem(event.reason));
window.addEventListener("hashchange", route);
refreshScore().then(route);
