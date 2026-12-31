// THE DEMO: answers the questions that server.py normally answers.
// Recordings come from data/, your progress stays in this browser, and
// worker.js runs the code you write. The rules are copied from engine/brain.py.

const DEMO = { files: {}, worker: null, SECONDS: 20 };
const demoFile = (name) => DEMO.files[name] ??= fetch(`data/${name}.json`).then((reply) => {
  if (!reply.ok) throw new Error("This page didn't load. Check your connection and try again.");
  return reply.json();
}).catch((problem) => { delete DEMO.files[name]; throw problem; });

// ---------- remembering ----------

const demoMemory = () => {
  try { return { done: {}, skills: {}, answers: [], xp: 0, ...JSON.parse(localStorage.getItem("kaizen-demo")) }; }
  catch { return { done: {}, skills: {}, answers: [], xp: 0 }; }
};
const demoSave = (memory) => localStorage.setItem("kaizen-demo", JSON.stringify(memory));
const demoChance = (score, difficulty) => 1 / (1 + 10 ** ((difficulty - score) / 40));
const demoSkill = (memory, home, name) => memory.skills[name] ?? { score: home.start, box: 0, due: null };
const demoCombo = (memory) => { // how many right answers in a row
  const last = memory.answers.findLastIndex((a) => !a.correct);
  return memory.answers.length - 1 - last;
};

function demoAnswer(home, { skill, difficulty, correct, mistake }) {
  const memory = demoMemory(), me = demoSkill(memory, home, skill), now = Date.now() / 1000;
  const score = Math.max(0, Math.min(100, me.score + home.step * ((correct ? 1 : 0) - demoChance(me.score, difficulty))));
  let { box, due } = me;
  if (!correct) [box, due] = [0, now + home.reviewAfter[0]];
  else if (due === null || now >= due) {
    box = Math.min(box + 1, home.reviewAfter.length - 1);
    due = now + home.reviewAfter[box];
  }
  memory.skills[skill] = { score, box, due };
  memory.answers = [...memory.answers, { skill, correct, mistake }].slice(-100);
  const combo = demoCombo(memory), xp = correct ? 10 + 2 * Math.min(combo - 1, 5) : 0;
  memory.xp += xp;
  demoSave(memory);
  return { skill, combo, xp, total_xp: memory.xp, hint: home.mistakes[mistake] };
}

function demoFinish(home, level, stage) {
  const memory = demoMemory(), done = memory.done[level] ??= [];
  if (done.includes(stage)) return 0;
  done.push(stage);
  memory.xp += home.stageXp[stage];
  demoSave(memory);
  return home.stageXp[stage];
}

// ---------- deciding ----------

function demoPick(home, questions, count = 6) {
  const memory = demoMemory(), chosen = [], steps = new Set(), perLine = {};
  const fit = (q) => Math.abs(demoChance(demoSkill(memory, home, q.skill).score, q.difficulty) - home.target) + Math.random() * 0.15;
  const pool = questions.map((q) => [fit(q), q]).sort((a, b) => a[0] - b[0]).map(([, q]) => q);
  for (const most of [1, 2, 3]) {
    for (const q of pool) {
      const line = `${q.line} ${q.kind}`;
      if (chosen.length === count || steps.has(q.step) || (perLine[line] ?? 0) >= most) continue;
      chosen.push(q);
      steps.add(q.step);
      perLine[line] = (perLine[line] ?? 0) + 1;
    }
  }
  return chosen.sort((a, b) => a.step - b.step);
}

function demoNext(home, memory) {
  const levelFor = (skill) => home.levels.find((lv) => lv.skill === skill);
  const score = (s) => demoSkill(memory, home, s).score;
  const weakest = (skills) => skills.reduce((a, b) => (score(b) < score(a) ? b : a));
  const last = memory.answers.at(-1)?.skill;
  const recent = memory.answers.filter((a) => a.skill === last).slice(-4);
  if (recent.length === 4 && recent.filter((a) => a.correct).length <= 1 && home.needs[last].length) {
    const easier = weakest(home.needs[last]);
    if (levelFor(easier)) return { level: levelFor(easier).id, stage: "predict", reason: `${last[0].toUpperCase()}${last.slice(1)} is being tough. A quick round of ${easier} will make it easier.` };
  }
  const due = Object.entries(memory.skills).filter(([, s]) => s.due <= Date.now() / 1000).sort((a, b) => a[1].due - b[1].due);
  for (const [skill] of due) {
    const level = levelFor(skill);
    if (level && memory.done[level.id]?.includes("predict")) return { level: level.id, stage: "predict", reason: `Time to refresh ${skill} before it fades.` };
  }
  for (const { id } of home.levels) {
    const stage = home.stages.find((s) => !memory.done[id]?.includes(s));
    if (stage) return { level: id, stage, reason: memory.done[id] ? "Pick up where you left off." : "Your next level." };
  }
  return { level: levelFor(weakest(Object.keys(home.needs))).id, stage: "predict", reason: "You've finished every level!" };
}

function demoHabit(home, memory) {
  const count = {};
  for (const { mistake } of memory.answers.slice(-30)) if (mistake) count[mistake] = (count[mistake] ?? 0) + 1;
  const [mistake, times] = Object.entries(count).sort((a, b) => b[1] - a[1])[0] ?? [];
  return times >= 3 ? home.mistakes[mistake] : null;
}

// ---------- running the player's code ----------

function demoRun(job, code, data, timeUp) {
  const note = document.getElementById("demo-note");
  DEMO.worker ??= new Worker("worker.js", { type: "module" });
  note.textContent = "Getting Python ready. The first time takes a little while...";
  return new Promise((done, fail) => {
    let clock = null;
    const stop = () => { clearTimeout(clock); note.textContent = ""; };
    const restart = () => { DEMO.worker?.terminate(); DEMO.worker = null; };
    DEMO.worker.onerror = () => { stop(); restart(); fail(new Error("Python didn't start in this browser. Check your connection and try again.")); };
    DEMO.worker.onmessage = ({ data: { started, result } }) => {
      if (started) {
        note.textContent = "Running your code...";
        clock = setTimeout(() => { stop(); restart(); done({ steps: [], results: [], passed: false, questions: [],
          error: { type: "TimeUp", line: null, message: "The code ran too long.", hint: timeUp } }); }, DEMO.SECONDS * 1000);
        return;
      }
      stop();
      if (result.problem) { restart(); fail(new Error(result.problem)); } else done(result);
    };
    DEMO.worker.postMessage({ job, code, data });
  });
}

const demoCannot = (what) => ({ steps: [], results: [], passed: false, questions: [], error: { type: "Not in the demo", line: null,
  message: `${what} can't run in a browser`, hint: "Everything else on this page works. To run this part too, get the full game from GitHub." } });

// ---------- the same actions as server.py ----------

async function demoApi(action, ask) {
  const home = await demoFile("home");
  if (action === "home") {
    const memory = demoMemory();
    return { ...home, xp: memory.xp, combo: demoCombo(memory), next: demoNext(home, memory), habit: demoHabit(home, memory),
      levels: home.levels.map((lv) => ({ ...lv, done: memory.done[lv.id] ?? [] })),
      skills: home.skills.map(({ name }) => ({ name, score: Math.round(demoSkill(memory, home, name).score), seen: name in memory.skills })) };
  }
  if (action === "answer") return demoAnswer(home, ask);
  if (action === "finish") return { xp: demoFinish(home, ask.level, ask.stage) };
  if (action === "record" && typeof ask.code === "string") {
    if (ask.language === "shell") return demoCannot("Linux commands");
    if (/\btorch\b/.test(ask.code)) return demoCannot("PyTorch");
    return demoRun({ action, ask }, ask.code, null, home.timeUp);
  }
  if (!home.levels.some((lv) => lv.id === ask.level)) throw new Error("There is no such level.");
  const file = await demoFile(ask.level);
  if (action === "level") return { ...file.level, done: demoMemory().done[ask.level] ?? [] };
  if (action === "solution") return file.solution[ask.stage];
  if (action === "record") {
    if (ask.card !== undefined) return file.cards[ask.card];
    if (!ask.fresh) return file.watch;
    const round = file.rounds[Math.floor(Math.random() * file.rounds.length)];
    return { ...round, questions: demoPick(home, round.questions) };
  }
  if (action === "check") {
    if (!file.runs) return demoCannot(file.level.language === "shell" ? "Linux commands" : "PyTorch");
    const result = await demoRun({ action, ask }, `${ask.code}\n${file.solution[ask.stage].code}`, file.data, home.timeUp);
    if (result.passed) {
      result.xp = demoFinish(home, ask.level, ask.stage);
      if (result.xp) demoAnswer(home, { skill: file.level.skill, difficulty: ask.stage === "fix" ? 45 : 60, correct: true });
    }
    return result;
  }
  throw new Error("The demo doesn't know that action.");
}
