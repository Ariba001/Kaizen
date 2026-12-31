// THE NETWORK PICTURES: neurons, wires, and the blame that flows back.
// It uses the helpers from maths.js, models.js and learners.js.
// A wire is as thick as its weight. Green says yes, and red says no.

const YES = "#2b8a3e", NO = "#d6336c", BLAME = "#e8590c";
const wire = (x1, y1, x2, y2, weight, more = "") =>
  mline(x1, y1, x2, y2, weight < 0 ? NO : YES, Math.min(16, 2 + Math.abs(weight) * 2.6), more);
const near = (a, b) => Math.abs(a - b) < 0.02;

// A circle with its name above and its number inside
const neuron = (name, value, fill = "#ffe08a", r = 30) =>
  ball(0, 0, r, value === undefined ? "#e6eaf2" : fill) + say(0, 7, value === undefined ? "?" : neat(value), 20, value === undefined ? GREY : INK) +
  outlined(say(0, -r - 8, name, 15, GREY));

// The slopes PyTorch keeps in .grad, such as {w1: -48}
function slopesIn(step) {
  if (step.slopes) return step.slopes; // the small pictures bring their own
  const found = {};
  for (const [name, value] of Object.entries(step.frames.at(-1).vars)) {
    if (value.grad && value.grad !== "None") found[name] = Number(value.grad);
  }
  return found;
}

// ---------- one neuron that says yes or no ----------

function drawNeuron(step) {
  const { x, w, push, total, bias, score } = numbersIn(step), fires = varText(step, "fires"), things = [];
  // An old score or an old yes doesn't belong to new inputs, so don't draw it.
  const sum = x && w ? x.reduce((all, v, i) => all + v * w[i], 0) : undefined;
  const fresh = score !== undefined && near(score, sum + bias);
  ["sun", "friends", "rain"].forEach((name, i) => {
    const y = 58 + i * 92;
    if (w) {
      const pushes = push && x && near(push[i], x[i] * w[i]);
      things.push(put(`wire-${i}`, 0, 0, wire(100, y, 318, 150, w[i])));
      things.push(put(`weight-${i}`, 205, y + (150 - y) * 0.46 + [-24, -12, 36][i], outlined(say(0, 0, pushes ? `× ${w[i]} = ${push[i]}` : `× ${w[i]}`, 17, w[i] < 0 ? NO : YES))));
    }
    things.push(put(`in-${i}`, 80, y, neuron(name, x?.[i], "#cfe3ff", 26)));
  });
  const inside = fresh ? score : total !== undefined && near(total, sum) ? total : undefined;
  things.push(put("neuron", 350, 150, neuron(fresh ? "score" : "total", inside, "#ffe08a", 40)));
  if (bias !== undefined) things.push(put("bias", 350, 222, outlined(say(0, 0, `bias ${neat(bias)}`, 17, bias < 0 ? NO : YES))));
  const known = fires !== undefined && fresh && (fires === "True") === (score > 0), on = known && fires === "True";
  const rays = [0, 45, 90, 135, 180, 225, 270, 315].map((d) => `<path d="M0,-44 V-58" transform="rotate(${d})" stroke="#ffc53d" stroke-width="6" stroke-linecap="round"/>`).join("");
  things.push(put("out", 0, 0, mline(392, 150, 488, 150, INK, 4)));
  things.push(put("lamp", 540, 150, (on ? rays : "") + ball(0, 0, 34, on ? "#ffc53d" : "#c9d1de") +
    say(0, 7, known ? (on ? "yes" : "no") : "?", 20) + say(0, 88, !known ? "" : on ? "Off to the park!" : "Byte stays in", 17, INK)));
  return things;
}

// ---------- straight lines and bent lines ----------

const lineNames = (step) => Object.entries(numbersIn(step)).filter(([name, v]) => name !== "x" && Array.isArray(v));
function setUpBends(holder, steps) {
  const ys = steps.flatMap((s) => lineNames(s).flatMap(([, v]) => v));
  holder.from = Math.min(-1, ...ys) - 0.5;
  holder.to = Math.max(1, ...ys) + 0.5;
}
function drawBends(step, holder) {
  const { from, to } = holder, { x } = numbersIn(step), lines = lineNames(step), things = [];
  const px = (v) => 60 + ((v + 3.3) / 6.6) * 440, py = (v) => 14 + ((to - v) / (to - from)) * (H - 28);
  const marks = [-3, -2, -1, 1, 2, 3].map((v) => say(px(v), py(0) + 18, v, 13, GREY)).join("");
  things.push(put("axes", 0, 0, mline(px(-3.3), py(0), px(3.3), py(0), INK, 2.5) + mline(px(0), 14, px(0), H - 14, INK, 2.5) + marks));
  if (!x) return things;
  lines.forEach(([name, ys], i) => {
    const newest = i === lines.length - 1, color = colourFor(holder, name);
    things.push(put(`line-${name}`, 0, 0, `<g opacity="${newest ? 1 : 0.28}"><polyline points="${ys.map((y, k) => `${px(x[k])},${py(y)}`).join(" ")}" fill="none" stroke="${color}" stroke-width="${newest ? 6 : 4}" stroke-linejoin="round" stroke-linecap="round"/></g>`));
    if (newest) ys.forEach((y, k) => things.push(put(`dot-${k}`, px(x[k]), py(y), ball(0, 0, 7, color))));
    things.push(put(`word-${name}`, 520, 34 + i * 26, `<g opacity="${newest ? 1 : 0.55}">${ball(0, -5, 6, color)}${say(14, 0, name, 17, INK, "start")}</g>`));
  });
  if (!lines.length) x.forEach((v, k) => things.push(put(`dot-${k}`, px(v), py(0), ball(0, 0, 7, "#fff"))));
  return things;
}

// ---------- a small network: 2 inputs, 3 hidden neurons, 1 answer ----------

function drawTeam(step) {
  const { x, w1, total, hidden, w2, out } = numbersIn(step), things = [];
  const inY = (i) => 95 + i * 120, midY = (i) => 54 + i * 102;
  // The weight stands on its wire, close to the neuron that owns it.
  const label = (key, x1, y1, x2, y2, weight, part) => put(key, x1 + (x2 - x1) * part, y1 + (y2 - y1) * part + 5, outlined(say(0, 0, neat(weight), 19, weight < 0 ? NO : YES)));
  const words = [];
  (w1 ?? []).forEach((row, r) => row.forEach((weight, c) => {
    const quiet = hidden && hidden[r] === 0;
    things.push(put(`wire-${r}-${c}`, 0, 0, `<g opacity="${quiet ? 0.3 : 1}">${wire(100, inY(c), 300, midY(r), weight)}</g>`));
    words.push(label(`weight-${r}-${c}`, 100, inY(c), 300, midY(r), weight, c ? 0.62 : 0.78));
  }));
  (w2 ?? []).forEach((weight, r) => {
    things.push(put(`last-${r}`, 0, 0, `<g opacity="${hidden && hidden[r] === 0 ? 0.3 : 1}">${wire(332, midY(r), 520, 156, weight)}</g>`));
    words.push(label(`last-word-${r}`, 332, midY(r), 520, 156, weight, 0.5));
  });
  things.push(...words);
  [0, 1].forEach((i) => things.push(put(`in-${i}`, 80, inY(i), neuron(`x[${i}]`, x?.[i], "#cfe3ff"))));
  [0, 1, 2].forEach((i) => {
    const value = hidden?.[i] ?? total?.[i];
    things.push(put(`mid-${i}`, 316, midY(i), neuron(hidden ? `hidden[${i}]` : `total[${i}]`, value, hidden && value === 0 ? "#c9d1de" : value < 0 ? "#ffcdc7" : "#ffe08a", 28)));
  });
  things.push(put("out", 548, 156, neuron("out", out, "#c3e8a8", 34)));
  return things;
}

// ---------- the blame game: forward on top, slopes back below ----------

function drawBlame(step) {
  const v = numbersIn(step), slopes = slopesIn(step), things = [], y = 104, spots = { x: 60, h: 235, guess: 410, loss: 575 };
  const later = v.new_guess !== undefined || v.new_loss !== undefined;
  // Once a weight has moved, the old guess isn't true any more, so show a "?".
  const now = v.w1 * v.w2 * v.x, fresh = v.guess !== undefined && near(v.guess, now);
  const shown = { x: v.x, h: later || fresh ? v.w1 * v.x : near(v.h, v.w1 * v.x) ? v.h : undefined,
    guess: later ? now : fresh ? v.guess : undefined, loss: v.new_loss ?? (fresh && !later ? v.loss : undefined) };
  [["w1", "x", "h"], ["w2", "h", "guess"]].forEach(([name, a, b]) => {
    if (v[name] === undefined) return;
    things.push(put(`wire-${name}`, 0, 0, wire(spots[a] + 30, y, spots[b] - 30, y, v[name])));
    things.push(put(`word-${name}`, (spots[a] + spots[b]) / 2, y - 20, outlined(say(0, 0, `${name} = ${neat(v[name])}`, 17, v[name] < 0 ? NO : YES))));
  });
  things.push(put("wire-loss", 0, 0, `<g opacity="${shown.loss === undefined ? 0.3 : 1}">${mline(spots.guess + 32, y, spots.loss - 38, y, INK, 4, DASH)}</g>`));
  for (const [name, value] of Object.entries(shown)) {
    things.push(put(name, spots[name], y, neuron(name === "h" && v.h === undefined ? "w1 × x" : name, value, { x: "#cfe3ff", loss: "#ffcdc7" }[name] ?? "#ffe08a", name === "loss" ? 36 : 30)));
  }
  const hope = v.y ?? (v.guess !== undefined ? 10 : undefined);
  if (hope !== undefined) things.push(put("hope", spots.loss, 34, say(0, 0, `right answer: ${neat(hope)}`, 15, YES)));

  // The blame goes from right to left. It is old news once the weights have moved.
  const back = (key, from, to, value, words) => things.push(put(key, 0, 0, `<path d="M${from},${y + 44} V${y + 78} H${to} V${y + 56}" fill="none" stroke="${BLAME}" stroke-width="${Math.min(12, 3 + Math.abs(value) / 8)}" stroke-linejoin="round" opacity="${later ? 0.35 : 1}"/>` +
    `<path d="M${to},${y + 42} l-10,16 h20 Z" fill="${BLAME}" opacity="${later ? 0.35 : 1}"/>${say((from + to) / 2, y + 104, words, 16, BLAME)}`));
  if (v.d_guess !== undefined) back("back-guess", spots.loss, spots.guess + 8, v.d_guess, `d_guess ${neat(v.d_guess)}`);
  if (v.d_h !== undefined) back("back-h", spots.guess - 8, spots.h + 8, v.d_h, `d_h ${neat(v.d_h)}`);
  // Each weight gets a tag with its own share.
  for (const [name, a, b] of [["w1", "x", "h"], ["w2", "h", "guess"]]) {
    const share = v[`d_${name}`] ?? slopes[name];
    if (share === undefined) continue;
    const text = v[`d_${name}`] !== undefined ? `d_${name} = ${neat(share)}` : `${name}.grad = ${neat(share)}`;
    things.push(put(`share-${name}`, (spots[a] + spots[b]) / 2, 252, `<rect x="-78" y="-22" width="156" height="36" rx="18" fill="${share ? "#ffe3d1" : "#e6eaf2"}" stroke="${BLAME}" stroke-width="2.5"/>${say(0, 3, text, 17, BLAME)}`));
  }
  // With PyTorch, one arrow runs all the way back. Twice the true slope means it piled up.
  if (slopes.w2) {
    const path = (to) => `<path d="M${to},${y + 40} l-9,15 h18 Z" fill="${BLAME}"/>`;
    things.push(put("tape-back", 0, 0, `<g opacity="${later ? 0.35 : 1}"><path d="M${spots.loss},${y + 44} V${y + 84} H${spots.x}" fill="none" stroke="${BLAME}" stroke-width="5" stroke-linejoin="round"/>` +
      ["x", "h", "guess"].map((n) => mline(spots[n], y + 84, spots[n], y + 56, BLAME, 5) + path(spots[n])).join("") + "</g>"));
    const real = 2 * (v.guess - 10) * v.w1 * v.x;
    if (!later && fresh && near(slopes.w2, 2 * real)) things.push(put("pile", 235, 290, say(0, 0, "Piled up: old slope + new slope", 17, "#c2255c")));
  }
  if (Object.keys(slopes).length) things.push(put("tape", spots.loss - 20, 256, say(0, 0, "found by backward()", 14, GREY)));
  return things;
}

// ---------- the coach moves the line ----------

function drawCoach(step, holder) {
  const things = drawFit(step, holder), slope = slopesIn(step).weight, { weight } = numbersIn(step);
  if (weight !== undefined) things.push(put("weight", 58, 52, outlined(say(0, 0, `weight ${neat(weight)}`, 18, LINE_COLOURS[0], "start"))));
  if (slope !== undefined) things.push(put("slope", 58, 76, outlined(say(0, 0, `slope ${neat(slope)}${slope < 0 ? ": go up" : slope > 0 ? ": go down" : ""}`, 18, BLAME, "start"))));
  return things;
}

// ---------- which picture goes with which level ----------

const COACH = { dots: [["size", "price"]], words: HOUSE, byHand: true, noBias: true };
Object.assign(MATHS, {
  "71-one-neuron": { draw: drawNeuron, setUp: none },
  "73-bend-it": { draw: drawBends, setUp: setUpBends },
  "74-team-work": { draw: drawTeam, setUp: none },
  "75-blame-game": { draw: drawBlame, setUp: none },
  "76-magic-tape": { draw: drawBlame, setUp: none },
  "77-the-coach": { draw: drawCoach, setUp: setUpFit, spec: COACH },
  "78-the-loop": { draw: drawCoach, setUp: setUpFit, spec: { ...COACH, losses: true } },
});

const TWO_HOUSES = { size: [1, 2], price: [2, 4] };
Object.assign(MATHS_SAMPLES, {
  "71-one-neuron": [{ x: [3, 1, 2], w: [2, 4, -3], bias: -2, score: 2 }, "", {}],
  "73-bend-it": [{ x: [-3, -2, -1, 0, 1, 2, 3], again: [-5, -3, -1, 1, 3, 5, 7], vee: [3, 2, 1, 0, 1, 2, 3] }, ""],
  "74-team-work": [{ x: [1, 2], w1: [[1, 2], [3, -2], [-1, 1]], hidden: [5, 0, 2], w2: [2, 4, -3], out: 5 }, ""],
  "75-blame-game": [{ x: 2, y: 10, w1: 1, w2: 3, h: 2, guess: 6, loss: 16, d_guess: -8, d_h: -24, d_w1: -48, d_w2: -16 }, ""],
  "76-magic-tape": [{ x: 2, w1: 1, w2: 3, guess: 6, loss: 16 }, "", { slopes: { w1: -48, w2: -16 } }],
  "77-the-coach": [{ ...TWO_HOUSES, weight: 1.5, guess: [1.5, 3] }, "", { slopes: { weight: -5 } }],
  "78-the-loop": [{ ...TWO_HOUSES, weight: 1.75, guess: [1.75, 3.5], losses: [10, 2.5, 0.6, 0.2] }, "", { slopes: {} }],
});
ARRAY_SAMPLES["72-tensor-box"] = sampleArrays({ a: [[1, 2, 3], [4, 5, 6]], totals: [5, 7, 9] }, { axis: { name: "a", axis: 0 } });
