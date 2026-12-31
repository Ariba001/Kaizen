// THE MODEL PICTURES: machine learning on the same few dots.
// It uses the helpers from maths.js. Models from scikit-learn come with a list
// of points (step.models), and models made by hand are drawn from their numbers.

const KIND_COLOURS = ["#8b7cf0", "#ffc53d"];
const LINE_COLOURS = ["#e8590c", "#2447d8", "#ae3ec9"];
// Every array as one flat list, with True as 1 and text without its quotes
function listsIn(step) {
  const found = {};
  for (const [name, value] of Object.entries(step.frames.at(-1).vars)) {
    const thing = step.heap[value.ref];
    if (thing?.kind === "array" && thing.cells) {
      found[name] = thing.cells.map((c) => (c === "True" ? 1 : c === "False" ? 0 : Number(c)));
    } else if (thing?.kind === "list" && thing.items) {
      found[name] = thing.items.map(([, v]) => Number(v.text));
    }
  }
  return found;
}

// ---------- dots with a line through them ----------

function setUpFit(holder, steps) {
  const { spec } = holder, xs = [], ys = [];
  for (const step of steps) {
    const lists = listsIn(step);
    for (const [x, y] of spec.dots) { xs.push(...(lists[x] ?? [])); ys.push(...(lists[y] ?? [])); }
    if (lists[spec.asked]) xs.push(...lists[spec.asked]);
    if (lists[spec.asked] && lists.guess) ys.push(...lists.guess);
  }
  if (!xs.length) { xs.push(0, 5); ys.push(0, 10); }
  const wide = spec.losses ? 450 : W;
  const [left, right] = [Math.min(...xs) - 0.6, Math.max(...xs) + 0.6];
  const [low, high] = spec.chance ? [-0.12, 1.12] : [Math.min(0, ...ys) - 1, Math.max(...ys) + 2];
  holder.plot = { left, right, low, high, wide,
    x: (v) => 44 + ((v - left) / (right - left)) * (wide - 60), y: (v) => 12 + ((high - v) / (high - low)) * (H - 48) };
}

function drawFit(step, holder) {
  const { spec, plot } = holder, lists = listsIn(step), numbers = numbersIn(step);
  const { x, y, left, right, low, high, wide } = plot, things = [], floor = y(Math.max(low, 0));
  // Lines are cut off at the edges of the plot.
  const inside = (art) => `<svg x="44" y="12" width="${wide - 60}" height="${H - 48}" viewBox="44 12 ${wide - 60} ${H - 48}">${art}</svg>`;
  const curve = (points, color, more = "") => inside(`<polyline points="${points.map(([a, b]) => `${x(a)},${y(b)}`).join(" ")}" fill="none" stroke="${color}" stroke-width="5" stroke-linejoin="round" ${more}/>`);
  const along = Array.from({ length: 121 }, (_, i) => left + ((right - left) * i) / 120);

  const marks = [];
  for (let v = Math.ceil(left); v <= right; v += 1) marks.push(say(x(v), H - 18, v, 13, GREY));
  const jump = spec.chance ? 0.5 : Math.max(1, Math.ceil((high - low) / 6));
  for (let v = 0; v <= high; v += jump) marks.push(say(36, y(v) + 5, neat(v), 13, GREY, "end"));
  things.push(put("axes", 0, 0, mline(44, floor, wide - 16, floor, INK, 2.5) + mline(44, 12, 44, H - 36, INK, 2.5) +
    marks.join("") + say((44 + wide) / 2, H - 2, spec.words[0], 14, GREY) + say(50, 24, spec.words[1], 14, GREY, "start")));
  if (spec.chance) things.push(put("half", 0, 0, mline(44, y(0.5), wide - 16, y(0.5), GREY, 2, DASH)));

  const lines = []; // [name, colour, the points]
  const { weight, bias = spec.noBias ? 0 : undefined } = numbers;
  if (spec.byHand && weight !== undefined && bias !== undefined) {
    const says = (v) => (spec.chance ? 1 / (1 + Math.exp(-(weight * v + bias))) : weight * v + bias);
    if (!spec.chance || lists.chance) lines.push(["by hand", LINE_COLOURS[0], along.map((v) => [v, says(v)])]);
    const [xs, ys] = spec.dots[0].map((n) => lists[n]);
    // A stick from each dot to the line shows how far off the guess is.
    if (!spec.chance && lists.guess && xs && ys && xs.every((v, i) => Math.abs(lists.guess[i] - says(v)) < 0.02)) {
      xs.forEach((v, i) => things.push(put(`stick-${i}`, 0, 0, mline(x(v), y(ys[i]), x(v), y(says(v)), "#c2255c", 4, DASH))));
    }
  }
  (step.models ?? []).forEach((model, i) => lines.push([model.name, LINE_COLOURS[i], model.points]));
  (spec.bends ?? []).forEach((name, i) => {
    if (lists[name]) lines.push([name, LINE_COLOURS[i], along.map((v) => [v, lists[name].reduce((sum, c) => sum * v + c, 0)])]);
  });
  lines.forEach(([name, color, points], i) => {
    things.push(put(`line-${name}`, 0, 0, curve(points, color)));
    if (name !== "by hand") things.push(put(`word-${name}`, wide - 22, floor - 12 - (lines.length - 1 - i) * 22, `<g stroke="#d3f0ea" stroke-width="5" paint-order="stroke">${say(0, 0, name, 17, color, "end")}</g>`));
  });

  // Later pairs replace the first one, such as x_train and x_test after a split.
  const pairs = spec.dots.map(([a, b], n) => [lists[a], lists[b], n]).filter(([a, b]) => a && b);
  const split = spec.split && pairs.length > 1;
  for (const [xs, ys, n] of split ? pairs.slice(1) : pairs) {
    const fresh = n > 0 && n === spec.dots.length - 1;
    xs.forEach((v, i) => things.push(put(spec.split ? `dot-${v}` : `dot-${n}-${v}`, x(v), y(ys[i]),
      fresh ? `<circle r="9" fill="#fff" stroke="#2447d8" stroke-width="4"/>` : ball(0, 0, 9, spec.chance ? KIND_COLOURS[ys[i]] : "#7cc55b"))));
  }
  if (pairs.length > 1) {
    things.push(put("key", 60, 44, ball(0, 0, 7, "#7cc55b") + say(14, 5, "to learn from", 14, INK, "start") +
      `<circle cy="22" r="7" fill="#fff" stroke="#2447d8" stroke-width="3"/>` + say(14, 27, "kept for the test", 14, INK, "start")));
  }
  if (lists[spec.asked] && lists.guess) {
    lists[spec.asked].forEach((v, i) => things.push(put(`asked-${i}`, x(v), y(lists.guess[i]),
      `<path d="M0,-13 L4,-4 L13,-4 L6,3 L9,12 L0,6 L-9,12 L-6,3 L-13,-4 L-4,-4 Z" fill="#ffc53d" stroke="${INK}" stroke-width="2"/>`)));
  }
  if (!spec.losses && numbers.loss !== undefined) things.push(put("loss", wide - 24, 30, say(0, 0, `loss ${neat(numbers.loss)}`, 20, "#c2255c", "end")));
  if (spec.losses) things.push(...drawLosses(lists.losses ?? []));
  return things;
}

// Little bars that show the loss getting smaller, turn by turn
function drawLosses(losses) {
  const most = Math.max(1, ...losses), things = [put("losses", 0, 0, say(545, 26, "loss each turn", 15, "#c2255c") + mline(470, H - 36, 624, H - 36, INK, 2.5))];
  losses.slice(-6).forEach((loss, i) => {
    const high = Math.max(3, (loss / most) * 190);
    things.push(put(`loss-${i}`, 474 + i * 38, H - 36 - high, `<rect width="30" height="${high}" rx="4" fill="#c2255c"/>${say(15, -6, neat(loss), 13)}`));
  });
  return things;
}

// ---------- the nearest neighbours ----------

function drawNeighbours(step) {
  const { new: fresh } = numbersIn(step), { fruits, kinds, distance, near, answer } = listsIn(step), things = [];
  const x = (v) => 150 + v * 40, y = (v) => H - 34 - v * 30;
  const grid = [];
  for (let i = 0; i <= 8; i += 1) {
    grid.push(mline(x(i), y(0), x(i), y(8), i ? "#a9d9cf" : INK, i ? 1.5 : 2.5), mline(x(0), y(i), x(8), y(i), i ? "#a9d9cf" : INK, i ? 1.5 : 2.5));
    grid.push(say(x(i), H - 16, i, 13, GREY));
  }
  things.push(put("grid", 0, 0, grid.join("") + say(x(4), H - 1, "size", 14, GREY) + say(140, y(8) + 8, "sourness", 14, GREY, "end")));
  if (!fruits) return things;
  const spots = Array.from({ length: fruits.length / 2 }, (_, i) => [fruits[2 * i], fruits[2 * i + 1]]);
  if (fresh && distance) {
    spots.forEach(([a, b], i) => {
      const close = !near || near.includes(i);
      const [mx, my] = [(x(a) + x(fresh[0])) / 2, (y(b) + y(fresh[1])) / 2];
      things.push(put(`far-${i}`, 0, 0, `<g opacity="${close ? 1 : 0.2}">${mline(x(a), y(b), x(fresh[0]), y(fresh[1]), near && close ? "#e8590c" : GREY, near && close ? 4 : 2)}` +
        `<g stroke="#d3f0ea" stroke-width="5" paint-order="stroke">${say(mx, my + 5, neat(distance[i]), 13)}</g></g>`));
    });
  }
  spots.forEach(([a, b], i) => things.push(put(`fruit-${i}`, x(a), y(b), ball(0, 0, near?.includes(i) ? 14 : 10, kinds ? KIND_COLOURS[kinds[i]] : "#fff") +
    `<g stroke="#d3f0ea" stroke-width="4" paint-order="stroke">${say(16, 14, i, 13, GREY, "start")}</g>`)));
  if (fresh) {
    const told = step.frames.at(-1).vars.answer?.text ?? answer;
    const fill = told === undefined ? "#fff" : KIND_COLOURS[told === "True" ? 1 : 0];
    things.push(put("new", x(fresh[0]), y(fresh[1]), `<rect x="-12" y="-12" width="24" height="24" rx="5" fill="${fill}" stroke="#e8590c" stroke-width="4"/>${told === undefined ? say(0, 6, "?", 17) : ""}`));
  }
  if (kinds) things.push(put("key", 530, 90, ball(0, 0, 9, KIND_COLOURS[0]) + say(18, 6, "0 plum", 16, INK, "start") + ball(0, 30, 9, KIND_COLOURS[1]) + say(18, 36, "1 lemon", 16, INK, "start")));
  return things;
}

// ---------- the report card: ten emails in four boxes ----------

function drawReport(step) {
  const { real, guess } = listsIn(step), things = [];
  if (!real) return [put("none", W / 2, H / 2, say(0, 0, "No emails yet", 18, GREY))];
  // The same places as in confusion_matrix: real answers down, guesses across.
  const boxes = { "00": [20, 24, "fine, and left alone"], "01": [330, 24, "fine, but blamed"], 10: [20, 152, "spam, but missed"], 11: [330, 152, "spam, and caught"] };
  const filled = {};
  if (guess) {
    for (const [key, [bx, by, words]] of Object.entries(boxes)) {
      const good = key[0] === key[1], count = real.filter((r, i) => `${r}${guess[i]}` === key).length;
      things.push(put(`box-${key}`, bx, by, `<rect width="290" height="118" rx="12" fill="${good ? "#c3e8a8" : "#ffcdc7"}" stroke="${INK}" stroke-width="2.5"/>` +
        say(14, 24, words, 16, INK, "start") + say(274, 26, count, 22, INK, "end")));
    }
  }
  real.forEach((r, i) => {
    let place = [44 + i * 58, 130];
    if (guess) {
      const key = `${r}${guess[i]}`, n = filled[key] = (filled[key] ?? 0) + 1;
      place = [boxes[key][0] + 16 + ((n - 1) % 6) * 44, boxes[key][1] + 38 + Math.floor((n - 1) / 6) * 36];
    }
    things.push(put(`mail-${i}`, ...place, `<rect width="38" height="28" rx="4" fill="${r ? "#ff7f6b" : "#fff"}" stroke="${INK}" stroke-width="2"/>` +
      `<path d="M1,3 L19,17 L37,3" fill="none" stroke="${INK}" stroke-width="2"/>`));
  });
  if (!guess) things.push(put("key", 44, 100, say(0, 0, "Red emails are really spam.", 17, INK, "start")));
  return things;
}

// ---------- which picture goes with which level ----------

const HOUSE = ["rooms", "price"];
const MODELS = {
  "52-best-line": { draw: drawFit, setUp: setUpFit, spec: { dots: [["size", "price"]], words: HOUSE, byHand: true } },
  "53-line-learner": { draw: drawFit, setUp: setUpFit, spec: { dots: [["size", "price"]], words: HOUSE, byHand: true, losses: true } },
  "54-price-guesser": { draw: drawFit, setUp: setUpFit, spec: { dots: [["size", "price"]], words: HOUSE, asked: "new" } },
  "55-fair-test": { draw: drawFit, setUp: setUpFit, spec: { dots: [["size", "price"], ["x_train", "y_train"], ["x_test", "y_test"]], words: HOUSE, split: true } },
  "56-yes-or-no": { draw: drawFit, setUp: setUpFit, spec: { dots: [["hours", "passed"]], words: ["hours of study", "chance to pass"], byHand: true, chance: true } },
  "57-fruit-neighbours": { draw: drawNeighbours, setUp: () => {} },
  "58-too-clever": { draw: drawFit, setUp: setUpFit, spec: { dots: [["x", "y"], ["new_x", "new_y"]], words: ["x", "y"], bends: ["simple", "wild"] } },
  "59-report-card": { draw: drawReport, setUp: () => {} },
};
Object.assign(MATHS, MODELS);

const DOTS4 = { size: [1, 2, 3, 4], price: [3, 5, 6, 10] };
Object.assign(MATHS_SAMPLES, {
  "52-best-line": [{ ...DOTS4, weight: 1, bias: 2, guess: [3, 4, 5, 6] }, ""],
  "53-line-learner": [{ ...DOTS4, weight: 2, bias: 1, losses: [28, 14, 7, 2] }, ""],
  "54-price-guesser": [{ ...DOTS4, new: [5.5], guess: [12.6] }, "", { models: [{ name: "model", points: [[0.4, 1], [6.1, 14]] }] }],
  "55-fair-test": [{ size: [1, 2, 3, 4, 5], price: [3, 6, 5, 9, 10], x_train: [1, 3, 4], y_train: [3, 5, 9], x_test: [2, 5], y_test: [6, 10] }, "",
    { models: [{ name: "tree", points: [[0.5, 3], [2, 3], [2, 5], [3.5, 5], [3.5, 9], [5.5, 9]] }] }],
  "56-yes-or-no": [{ hours: [1, 2, 3, 4, 5], passed: [0, 0, 1, 1, 1], weight: 2, bias: -5, chance: [0, 0, 1, 1, 1] }, ""],
  "57-fruit-neighbours": [{ fruits: [[1, 2], [2, 1], [2, 3], [6, 5], [7, 7], [8, 6]], kinds: [0, 0, 0, 1, 1, 1], new: [6, 7], distance: [7, 7, 6, 2, 1, 2], near: [4, 3, 5] }, ""],
  "58-too-clever": [{ x: [1, 2, 3, 4], y: [2, 6, 5, 10], simple: [2.3, 0], wild: [2.5, -18, 41.5, -24] }, ""],
  "59-report-card": [{ real: [1, 1, 1, 0, 0, 0, 0], guess: [1, 1, 0, 1, 0, 0, 0] }, ""],
});
