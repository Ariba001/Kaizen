// THE LEARNER PICTURES: trees, crowds, groups and assembly lines.
// It uses the helpers from maths.js and models.js. Each drawer gets one
// snapshot and returns the things to draw.

const PEOPLE_COLOURS = ["#ff7f6b", "#4c9ef5", "#7cc55b", "#ae3ec9", "#ffc53d", "#0b7285"];
const varText = (step, name) => step.frames.at(-1).vars[name]?.text;
const outlined = (art) => `<g stroke="#d3f0ea" stroke-width="5" paint-order="stroke">${art}</g>`;
const starArt = `<path d="M0,-13 L4,-4 L13,-4 L6,3 L9,12 L0,6 L-9,12 L-6,3 L-13,-4 L-4,-4 Z" fill="#ffc53d" stroke="${INK}" stroke-width="2"/>`;

// An array as rows of text, or undefined if the program hasn't made it yet
function rowsOf(step, name) {
  const thing = step.heap[step.frames.at(-1).vars[name]?.ref];
  if (thing?.kind !== "array" || !thing.cells) return undefined;
  const cells = thing.cells.map((c) => c.replace(/^'|'$/g, "")), wide = thing.shape[1] ?? cells.length;
  return Array.from({ length: thing.shape.length > 1 ? thing.shape[0] : 1 }, (_, r) => cells.slice(r * wide, (r + 1) * wide));
}
const cellsOf = (step, name) => rowsOf(step, name)?.flat();
const pairsOf = (step, name) => rowsOf(step, name)?.map((row) => row.map(Number));

// ---------- a line of numbers, cut in two ----------

function setUpRuler(holder, steps) {
  const all = steps.flatMap((s) => cellsOf(s, holder.spec.dots) ?? []).map(Number);
  const low = Math.min(...all, 0), high = Math.max(...all, 1), room = (high - low) * 0.06;
  holder.ruler = { low: low - room, high: high + room, x: (v) => 30 + ((v - low + room) / (high - low + 2 * room)) * (W - 60) };
}

function drawRulerLine({ low, high, x }, words) {
  const gap = high - low > 25 ? 5 : 1, marks = [];
  for (let v = Math.ceil(low / gap) * gap; v <= high; v += gap) marks.push(say(x(v), 246, v, 13, GREY));
  return put("ruler", 0, 0, mline(30, 226, W - 30, 226, INK, 2.5) + marks.join("") + say(W / 2, 272, words, 14, GREY));
}

function drawQuestion(step, holder) {
  const { ruler } = holder, { x } = ruler, numbers = numbersIn(step), { temp, play } = listsIn(step), things = [];
  const says = step.models?.[0]?.points;
  if (says) {              // colour the ground with what the trained tree would say
    const wide = (W - 60) / 60;
    let art = "";
    for (let i = 0; i < 60; i += 1) {
      const at = 30 + i * wide, near = says.reduce((a, b) => (Math.abs(x(b[0]) - at) < Math.abs(x(a[0]) - at) ? b : a));
      art += `<rect x="${at}" y="70" width="${wide + 0.5}" height="154" fill="${KIND_COLOURS[near[1] > 0.5 ? 1 : 0]}" opacity="0.35"/>`;
    }
    things.push(put("ground", 0, 0, art + say(W / 2, 56, "what the tree says, everywhere", 16, INK)));
  } else if (numbers.border !== undefined) {
    const cut = x(numbers.border);
    things.push(put("cut", cut, 0, mline(0, 40, 0, 226, "#e8590c", 4, DASH) + outlined(say(0, 28, `below ${neat(numbers.border)}?`, 18, "#e8590c"))));
    for (const [name, middle] of [["mix_left", (30 + cut) / 2], ["mix_right", (cut + W - 30) / 2]]) {
      if (numbers[name] !== undefined) things.push(put(name, middle, 86, outlined(say(0, 0, `mix ${neat(numbers[name])}`, 18, numbers[name] ? "#c2255c" : "#2b8a3e"))));
    }
    if (numbers.mix !== undefined) things.push(put("mix", W - 20, 292, say(0, 0, `mix after the question: ${neat(numbers.mix)}`, 17, "#c2255c", "end")));
  }
  things.push(drawRulerLine(ruler, "degrees outside"));
  (temp ?? []).forEach((v, i) => things.push(put(`day-${i}`, x(v), 160, ball(0, 0, 13, play ? KIND_COLOURS[play[i]] : "#fff"))));
  if (play) things.push(put("key", 40, 290, ball(0, -5, 7, KIND_COLOURS[0]) + say(14, 0, "stayed in", 14, INK, "start") + ball(100, -5, 7, KIND_COLOURS[1]) + say(114, 0, "went out", 14, INK, "start")));
  return things;
}

function drawStreet(step, holder) {
  const { ruler } = holder, { x } = ruler, numbers = numbersIn(step), { weight, kinds } = listsIn(step), things = [];
  const { edge_cat: a, edge_dog: b, border } = numbers;
  if (a !== undefined && b !== undefined) {
    things.push(put("street", 0, 0, `<rect x="${x(a)}" y="60" width="${Math.max(0, x(b) - x(a))}" height="166" fill="#c9d1de"/>` + mline(x(a), 60, x(a), 226, INK, 3) + mline(x(b), 60, x(b), 226, INK, 3)));
  }
  if (numbers.street !== undefined) things.push(put("wide", (x(a) + x(b)) / 2, 210, say(0, 0, `${neat(numbers.street)} wide`, 17, INK)));
  if (border !== undefined) things.push(put("border", x(border), 0, mline(0, 60, 0, 190, "#e8590c", 4, DASH) + say(0, 48, `border ${neat(border)}`, 18, "#e8590c")));
  things.push(drawRulerLine(ruler, "weight in kilos"));
  (weight ?? []).forEach((v, i) => {
    const edge = v === a || v === b;
    things.push(put(`pet-${i}`, x(v), 135, `<g opacity="${b !== undefined && !edge ? 0.4 : 1}">${ball(0, 0, edge ? 17 : 13, kinds ? KIND_COLOURS[kinds[i]] : "#fff")}</g>`));
  });
  if (kinds) things.push(put("key", 40, 290, ball(0, -5, 7, KIND_COLOURS[0]) + say(14, 0, "cat", 14, INK, "start") + ball(60, -5, 7, KIND_COLOURS[1]) + say(74, 0, "dog", 14, INK, "start")));
  return things;
}

// ---------- the crowd of trees ----------

function drawCrowd(step) {
  const votes = pairsOf(step, "votes"), { real, crowd } = listsIn(step), things = [];
  const share = cellsOf(step, "share"), each = cellsOf(step, "each");
  const x = (c) => 190 + c * 82, tile = (yes, right) => `<rect x="-32" y="-19" width="64" height="38" rx="8" fill="${right === undefined ? "#fff" : right ? "#c3e8a8" : "#ffcdc7"}" stroke="${INK}" stroke-width="2.5"/>${say(0, 6, yes ? "cat" : "no", 17)}`;
  (votes ?? []).forEach((row, r) => {
    const y = 40 + r * 52;
    things.push(put(`tree-${r}`, 90, y, `<rect x="-5" y="4" width="10" height="18" fill="#9a6b3f"/><circle cy="-4" r="17" fill="#7cc55b" stroke="${INK}" stroke-width="2.5"/>`));
    row.forEach((v, c) => things.push(put(`vote-${r}-${c}`, x(c), y, tile(v, real ? v === real[c] : undefined))));
    if (each) things.push(put(`each-${r}`, x(row.length) - 14, y + 6, say(0, 0, `${Math.round(each[r] * 100)}% right`, 16, INK, "start")));
  });
  if (share) share.forEach((v, c) => things.push(put(`share-${c}`, x(c), 200, say(0, 0, neat(v), 16, "#2447d8"))));
  if (share) things.push(put("share", 90, 200, say(0, 0, "said cat", 16, "#2447d8")));
  if (crowd) {
    things.push(put("crowd", 90, 246, say(0, 0, "the crowd", 17, INK)));
    crowd.forEach((v, c) => things.push(put(`crowd-${c}`, x(c), 240, tile(v, real ? v === real[c] : undefined))));
    if (numbersIn(step).right !== undefined) things.push(put("right", x(crowd.length) - 14, 246, say(0, 0, `${Math.round(numbersIn(step).right * 100)}% right`, 16, INK, "start")));
  }
  return things.length ? things : [put("none", W / 2, H / 2, say(0, 0, "No trees yet", 18, GREY))];
}

// ---------- age and money on the same ruler ----------

function drawColumns(step) {
  const raw = pairsOf(step, "people"), scaled = pairsOf(step, "scaled"), rows = scaled ?? raw, things = [];
  const [low, high] = scaled ? [-2, 2] : [0, 100000], x = (v) => 110 + ((v - low) / (high - low)) * (W - 160);
  ["age", "money"].forEach((name, c) => {
    const y = 90 + c * 100, marks = [0, 1, 2, 3, 4].map((i) => low + ((high - low) * i) / 4);
    things.push(put(`track-${c}`, 0, 0, mline(110, y, W - 50, y, INK, 2.5) + say(90, y + 6, name, 18, INK, "end") + marks.map((m) => say(x(m), y + 36, m, 13, GREY)).join("")));
    (rows ?? []).forEach((row, i) => things.push(put(`person-${i}-${c}`, x(row[c]), y, `<g opacity="0.9">${ball(0, 0, 13, PEOPLE_COLOURS[i])}</g>`)));
  });
  const fresh = pairsOf(step, scaled ? "new_scaled" : "new");
  if (fresh) fresh[0].forEach((v, c) => things.push(put(`new-${c}`, x(v), 60 + c * 100, starArt)));
  things.push(put("title", W / 2, 30, say(0, 0, !rows ? "" : scaled ? "Now both columns matter" : "On one ruler, every age looks like 0", 18, scaled ? "#2b8a3e" : "#c2255c")));
  const near = numbersIn(step)[scaled ? "near" : "wrong"];
  if (near !== undefined) things.push(put("near", W / 2, 270, ball(-100, -5, 10, PEOPLE_COLOURS[near]) + say(-80, 0, `row ${near} is the nearest to the star`, 17, INK, "start")));
  return things;
}

// ---------- words turned into lamps ----------

function drawLamps(step) {
  const city = cellsOf(step, "city"), names = cellsOf(step, "names"), table = pairsOf(step, "table"), code = cellsOf(step, "code"), things = [];
  const colour = (word) => (names ? PEOPLE_COLOURS[names.indexOf(word)] : "#fff"), y = (r) => 74 + r * 52;
  (city ?? []).forEach((word, r) => things.push(put(`city-${r}`, 90, y(r), `<rect x="-52" y="-19" width="104" height="38" rx="8" fill="${colour(word)}" stroke="${INK}" stroke-width="2.5"/>${outlined(say(0, 6, word, 18))}`)));
  if (code && !table) code.forEach((v, r) => things.push(put(`code-${r}`, 200, y(r) + 7, say(0, 0, v, 22, "#c2255c"))));
  if (names) names.forEach((word, c) => things.push(put(`name-${c}`, 300 + c * 100, 34, say(0, 0, word, 18, INK))));
  (table ?? []).forEach((row, r) => row.forEach((v, c) => things.push(put(`lamp-${r}-${c}`, 300 + c * 100, y(r), ball(0, 0, 18, v ? PEOPLE_COLOURS[c] : "#eef1f6") + say(0, 6, v, 16, v ? INK : GREY)))));
  return things.length ? things : [put("none", W / 2, H / 2, say(0, 0, "No words yet", 18, GREY))];
}

// ---------- the assembly line ----------

function drawLine(step) {
  const vars = step.frames.at(-1).vars, told = varText(step, "machine"), ready = told?.startsWith("a trained"), guess = cellsOf(step, "guess"), things = [];
  const part = (x, name, lit, sub) => put(name, x, 130, `<rect x="-72" y="-42" width="144" height="84" rx="12" fill="${lit ? "#ffe08a" : "#eef1f6"}" stroke="${INK}" stroke-width="3"/>` + say(0, -6, name, 18) + say(0, 20, sub, 14, GREY));
  things.push(put("belt", 0, 0, mline(30, 190, W - 30, 190, INK, 5) + Array.from({ length: 15 }, (_, i) => ball(50 + i * 39, 201, 7, "#c9d1de")).join("")));
  if (told) things.push(part(250, "1. scale", ready, ready ? "knows averages" : "knows nothing"), part(430, "2. compare", ready, ready ? "keeps the rows" : "knows nothing"));
  const pile = (name, x, y, fill, words) => {
    const count = step.heap[vars[name]?.ref]?.shape?.[0];
    if (count) things.push(put(name, x, y, Array.from({ length: count }, (_, i) => `<rect x="0" y="${-i * 11}" width="86" height="9" rx="3" fill="${fill}" stroke="${INK}" stroke-width="1.5"/>`).join("") + say(43, 24, words, 14, INK)));
  };
  pile("x_train", 40, 150, "#7cc55b", "train rows");
  pile("x_test", 40, 258, "#4c9ef5", guess ? "test rows, used" : "test rows, waiting");
  if (guess) things.push(put("guess", 575, 134, starArt + say(0, 38, guess.join("  "), 20, INK)));
  if (numbersIn(step).score !== undefined) things.push(put("score", 430, 262, say(0, 0, `score ${neat(numbersIn(step).score)}`, 22, "#2b8a3e")));
  return things;
}

// ---------- every part gets a turn as the test ----------

function drawExams(step) {
  const folds = pairsOf(step, "folds"), { rows, test, scores } = listsIn(step), numbers = numbersIn(step), things = [];
  const count = rows?.length ?? 0, x = (i) => 60 + i * 66;
  if (!count) return [put("none", W / 2, H / 2, say(0, 0, "No rows yet", 18, GREY))];
  (folds ?? [[]]).forEach((fold, r) => {
    const now = test && String(test) === String(fold), y = 70 + r * 62;
    const seen = now || scores?.[r] !== undefined;
    for (let i = 0; i < count; i += 1) {
      const hidden = seen && fold.includes(i);
      things.push(put(`tile-${r}-${i}`, x(i), y, `<rect x="-28" y="-20" width="56" height="40" rx="7" fill="${hidden ? "#4c9ef5" : seen ? "#7cc55b" : "#fff"}" stroke="${now ? "#e8590c" : INK}" stroke-width="${now ? 4 : 2}"/>` + say(0, 6, i, 17)));
    }
    if (scores?.[r] !== undefined) things.push(put(`mark-${r}`, 520, y + 7, say(0, 0, `misses by ${neat(scores[r])}`, 17, "#c2255c")));
  });
  things.push(put("key", 40, 26, `<rect y="-12" width="16" height="16" rx="3" fill="#7cc55b" stroke="${INK}" stroke-width="2"/>${say(24, 2, "learns", 15, INK, "start")}<rect x="90" y="-12" width="16" height="16" rx="3" fill="#4c9ef5" stroke="${INK}" stroke-width="2"/>${say(114, 2, "tests", 15, INK, "start")}`));
  if (numbers.average !== undefined) things.push(put("average", 520, 262, say(0, 0, `average ${neat(numbers.average)}`, 21, "#c2255c")));
  return things;
}

// ---------- clues that change two piles ----------

function drawClues(step, holder) {
  const lists = listsIn(step), things = [], spec = holder.spec;
  const done = spec.piles.filter((name) => lists[name]);
  if (!done.length) return [put("none", W / 2, H / 2, say(0, 0, "No emails yet", 18, GREY))];
  const most = Math.max(1, ...lists[done[0]]);
  done.forEach((name, i) => {
    const x = 70 + i * 128;
    lists[name].forEach((v, k) => {
      const high = Math.max(2, (v / most) * 175);
      things.push(put(`${name}-${k}`, x + k * 46 - 23, 236 - high, `<rect x="-18" width="36" height="${high}" rx="4" fill="${k ? "#fff" : "#ff7f6b"}" stroke="${INK}" stroke-width="2.5"/>` + say(0, -8, neat(v), 16)));
    });
    things.push(put(`word-${name}`, x, 260, say(0, 0, spec.words[i], 16, INK)));
  });
  things.push(put("ground", 0, 0, mline(24, 236, W - 24, 236, INK, 2.5)));
  if (lists.chance) things.push(put("chance", W - 24, 30, say(0, 0, `spam: ${neat(lists.chance[0])},  fine: ${neat(lists.chance[1])}`, 19, "#c2255c", "end")));
  things.push(put("key", 40, 288, `<rect y="-12" width="14" height="14" rx="3" fill="#ff7f6b" stroke="${INK}" stroke-width="2"/>${say(22, 0, "spam", 14, INK, "start")}<rect x="76" y="-12" width="14" height="14" rx="3" fill="#fff" stroke="${INK}" stroke-width="2"/>${say(98, 0, "fine", 14, INK, "start")}`));
  return things;
}

// ---------- groups, and the best shadow ----------

function setUpDots(holder, steps) {
  holder.paper = paperFor(steps, holder.spec.dots);
}
// The moved dots get their own paper, so they can be drawn bigger.
function setUpShadow(holder, steps) {
  holder.papers = { table: paperFor(steps, ["table"]), moved: paperFor(steps, ["moved"]) };
}
function paperFor(steps, names) {
  const all = steps.flatMap((s) => names.flatMap((n) => pairsOf(s, n) ?? [])).filter((p) => p.length === 2);
  const xs = [0, 1, ...all.map((p) => p[0])], ys = [0, 1, ...all.map((p) => p[1])];
  const [left, right] = [Math.floor(Math.min(...xs)) - 1, Math.ceil(Math.max(...xs)) + 1], [low, high] = [Math.floor(Math.min(...ys)) - 1, Math.ceil(Math.max(...ys)) + 1];
  const unit = Math.min(W / (right - left), H / (high - low), 56), shift = (W - unit * (right - left)) / 2;
  return { left, right, low, high, unit, x: (v) => shift + (v - left) * unit, y: (v) => (H - unit * (high - low)) / 2 + (high - v) * unit };
}

function drawGroups(step, holder) {
  const { paper } = holder, { x, y } = paper, points = pairsOf(step, "points"), centers = pairsOf(step, "centers"), { group } = listsIn(step), things = [drawPaper(paper)];
  if (points && centers && group) points.forEach(([a, b], i) => things.push(put(`tie-${i}`, 0, 0, mline(x(a), y(b), x(centers[group[i]][0]), y(centers[group[i]][1]), LINE_COLOURS[group[i]], 2, 'opacity="0.45"'))));
  (points ?? []).forEach(([a, b], i) => things.push(put(`point-${i}`, x(a), y(b), ball(0, 0, 9, group ? LINE_COLOURS[group[i]] : "#fff"))));
  (centers ?? []).forEach(([a, b], i) => things.push(put(`center-${i}`, x(a), y(b), `<path d="M-11,-11 L11,11 M-11,11 L11,-11" stroke="${INK}" stroke-width="11" stroke-linecap="round"/><path d="M-11,-11 L11,11 M-11,11 L11,-11" stroke="${LINE_COLOURS[i]}" stroke-width="6" stroke-linecap="round"/>`)));
  return things;
}

function drawShadow(step, holder) {
  const moved = pairsOf(step, "moved"), paper = holder.papers[moved ? "moved" : "table"], { x, y } = paper, dots = moved ?? pairsOf(step, "table"), things = [drawPaper(paper)];
  const { best, direction, shadow } = listsIn(step), way = best ?? direction;
  if (moved && way) {
    const far = 14, color = best ? "#2447d8" : "#e8590c";
    things.push(put("way", 0, 0, mline(x(-far * way[0]), y(-far * way[1]), x(far * way[0]), y(far * way[1]), color, 4)));
    if (shadow) moved.forEach(([a, b], i) => {
      const long = a * way[0] + b * way[1], [p, q] = [long * way[0], long * way[1]];
      things.push(put(`drop-${i}`, 0, 0, mline(x(a), y(b), x(p), y(q), GREY, 2, DASH)), put(`shadow-${i}`, x(p), y(q), ball(0, 0, 7, "#ffc53d")));
    });
  }
  (dots ?? []).forEach(([a, b], i) => things.push(put(`point-${i}`, x(a), y(b), ball(0, 0, 9, "#7cc55b"))));
  const { part } = numbersIn(step);
  if (part !== undefined) things.push(put("part", W - 16, 28, outlined(say(0, 0, `keeps ${neat(part)}`, 19, "#c2255c", "end"))));
  return things;
}

// ---------- the contest between two models ----------

function drawContest(step) {
  const { rooms, garden, price } = listsIn(step), numbers = numbersIn(step), things = [];
  const top = Math.max(30, ...(price ?? [])), x = (v) => 40 + v * 26, y = (v) => 256 - (v / (top + 3)) * 226;
  things.push(put("axes", 0, 0, mline(40, 256, 370, 256, INK, 2.5) + mline(40, 20, 40, 256, INK, 2.5) + say(205, 292, "rooms", 14, GREY) + say(46, 28, "price", 14, GREY, "start") + [2, 4, 6, 8, 10, 12].map((v) => say(x(v), 274, v, 13, GREY)).join("")));
  if (rooms && price) rooms.forEach((r, i) => things.push(put(`house-${i}`, x(r), y(price[i]), ball(0, 0, 8, garden?.[i] ? "#7cc55b" : "#ffc53d"))));
  if (garden) things.push(put("key", 60, 50, ball(0, 0, 7, "#7cc55b") + say(14, 5, "garden", 14, INK, "start") + ball(0, 22, 7, "#ffc53d") + say(14, 27, "no garden", 14, INK, "start")));
  const marks = [["line", numbers.line_mark, "#e8590c"], ["tree", numbers.tree_mark, "#2447d8"]], known = marks.filter((m) => m[1] !== undefined), best = Math.max(...known.map((m) => m[1]));
  marks.forEach(([name, mark, color], i) => {
    if (mark === undefined) return;
    const y0 = 70 + i * 66;
    things.push(put(`bar-${name}`, 400, y0, say(0, -8, `${name}  ${neat(mark)}${known.length > 1 && mark === best ? "  wins" : ""}`, 17, INK, "start") + `<rect width="${Math.max(3, mark * 200)}" height="24" rx="5" fill="${color}"/><rect width="200" height="24" rx="5" fill="none" stroke="${INK}" stroke-width="2"/>`));
  });
  if (numbers.final !== undefined) things.push(put("final", 400, 210, say(0, 0, `final test: ${neat(numbers.final)}`, 21, "#2b8a3e", "start")));
  const guess = cellsOf(step, "guess"), fresh = pairsOf(step, "new");
  if (fresh && guess) things.push(put("guess", x(fresh[0][0]), y(Number(guess[0])), starArt));
  return things;
}

// ---------- which picture goes with which level ----------

const none = () => {};
Object.assign(MATHS, {
  "60-good-question": { draw: drawQuestion, setUp: setUpRuler, spec: { dots: "temp" } },
  "61-wise-crowd": { draw: drawCrowd, setUp: none },
  "62-loud-column": { draw: drawColumns, setUp: none },
  "63-word-lamps": { draw: drawLamps, setUp: none },
  "64-assembly-line": { draw: drawLine, setUp: none },
  "65-many-exams": { draw: drawExams, setUp: none },
  "66-word-detective": { draw: drawClues, setUp: none, spec: { piles: ["start", "after_win", "after_free", "after_work"], words: ["all emails", "\"win\"", "\"free\"", "\"meeting\""] } },
  "67-widest-street": { draw: drawStreet, setUp: setUpRuler, spec: { dots: "weight" } },
  "68-hidden-groups": { draw: drawGroups, setUp: setUpDots, spec: { dots: ["points", "centers"] } },
  "69-best-shadow": { draw: drawShadow, setUp: setUpShadow },
  "70-house-contest": { draw: drawContest, setUp: none },
});

const HOMES = { rooms: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], garden: [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1], price: [3, 7, 6, 12, 10, 15, 14, 20, 18, 23, 22, 28] };
Object.assign(MATHS_SAMPLES, {
  "60-good-question": [{ temp: [5, 10, 18, 22, 25, 35], play: [0, 0, 1, 1, 1, 0], border: 15 }, ""],
  "61-wise-crowd": [{ votes: [[1, 0, 0, 1], [0, 0, 1, 1], [1, 1, 1, 1]], real: [1, 0, 1, 1], crowd: [1, 0, 1, 1] }, ""],
  "62-loud-column": [{ people: [[25, 20000]], scaled: [[-1.2, -1], [-0.8, 1], [1.2, -1], [0.8, 1]] }, ""],
  "63-word-lamps": [{ city: ["Rome", "Oslo", "Rome", "Cairo"], names: ["Cairo", "Oslo", "Rome"], table: [[0, 0, 1], [0, 1, 0], [0, 0, 1], [1, 0, 0]] }, ""],
  "64-assembly-line": [{ x_train: [[1, 2], [2, 2], [3, 1], [4, 1]], guess: [1, 0] }, "", {}],
  "65-many-exams": [{ rows: [0, 1, 2, 3, 4, 5], folds: [[0, 1], [2, 3], [4, 5]], scores: [0.5, 0.3, 0.8] }, ""],
  "66-word-detective": [{ start: [50, 50], after_win: [40, 10], after_free: [36, 4] }, ""],
  "67-widest-street": [{ weight: [1, 2, 3, 7, 8, 10], kinds: [0, 0, 0, 1, 1, 1], edge_cat: 3, edge_dog: 7, border: 5 }, ""],
  "68-hidden-groups": [{ points: [[1, 1], [2, 1], [1, 3], [7, 6], [8, 7], [7, 8]], centers: [[1.3, 1.7], [7.3, 7]], group: [0, 0, 0, 1, 1, 1] }, ""],
  "69-best-shadow": [{ moved: [[-2, -3], [-1, -2], [0, 0], [1, 1], [2, 4]], direction: [0.6, 0.8], shadow: [1] }, ""],
  "70-house-contest": [{ ...HOMES, line_mark: 0.9, tree_mark: 0.6 }, ""],
});
