// THE MATHS PICTURES: one moving picture for each maths level.
// Each drawer gets the numbers from one snapshot and returns the things to draw.

const MATHS_COLOURS = ["#2447d8", "#e8590c", "#2b8a3e", "#ae3ec9", "#c2255c", "#0b7285", "#7a5b00", "#5f3dc4"];
const GREY = "#55627d", W = 640, H = 300;

// {name: number, or [numbers], or [[numbers]]} for the running function
function numbersIn(step) {
  const found = {};
  for (const [name, value] of Object.entries(step.frames.at(-1).vars)) {
    if (NOT_ARROWS.includes(name)) continue;
    const thing = step.heap[value.ref];
    if (value.type === "int" || value.type === "float") found[name] = Number(value.text);
    else if (thing?.kind === "array" && thing.cells && thing.shape.length <= 2) {
      const cells = thing.cells.map(Number), wide = thing.shape[1];
      found[name] = wide ? Array.from({ length: thing.shape[0] }, (_, r) => cells.slice(r * wide, (r + 1) * wide)) : cells;
    }
  }
  return found;
}
const NOT_ARROWS = ["parts"]; // two numbers, but not a direction
const isArrow = (v) => Array.isArray(v) && v.length === 2 && typeof v[0] === "number";
const isShape = (v) => Array.isArray(v) && v.length === 2 && Array.isArray(v[0]) && v[0].length > 2;
const mline = (x1, y1, x2, y2, color, wide = 3, more = "") =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${wide}" stroke-linecap="round" ${more}/>`;
const DASH = 'stroke-dasharray="7 6"';
const neat = (n) => String(Math.round(n * 100) / 100);

// ---------- the squared paper for arrows and shapes ----------

function setUpPaper(holder, steps) {
  const xs = [0, 1], ys = [0, 1];
  for (const step of steps) {
    for (const value of Object.values(numbersIn(step))) {
      if (isArrow(value)) { xs.push(value[0]); ys.push(value[1]); }
      if (isShape(value)) { xs.push(...value[0]); ys.push(...value[1]); }
    }
  }
  const [left, right] = [Math.floor(Math.min(...xs)) - 1, Math.ceil(Math.max(...xs)) + 1];
  const [low, high] = [Math.floor(Math.min(...ys)) - 1, Math.ceil(Math.max(...ys)) + 1];
  const unit = Math.min(W / (right - left), H / (high - low), 56);
  const shift = (W - unit * (right - left)) / 2;
  holder.paper = { left, right, low, high, unit,
    x: (v) => shift + (v - left) * unit, y: (v) => (H - unit * (high - low)) / 2 + (high - v) * unit };
}

function drawPaper({ left, right, low, high, x, y }) {
  const lines = [];
  for (let i = left; i <= right; i += 1) lines.push(mline(x(i), y(low), x(i), y(high), i ? "#a9d9cf" : INK, i ? 1.5 : 2.5));
  for (let i = low; i <= high; i += 1) lines.push(mline(x(left), y(i), x(right), y(i), i ? "#a9d9cf" : INK, i ? 1.5 : 2.5));
  return put("paper", 0, 0, lines.join(""));
}

function arrowArt(dx, dy, color, more = "", wide = 5) {
  const long = Math.hypot(dx, dy);
  if (long < 1) return ball(0, 0, 5, color);
  const [ux, uy] = [dx / long, dy / long], head = Math.min(14, long * 0.6);
  const [bx, by] = [dx - ux * head, dy - uy * head];
  return mline(0, 0, bx, by, color, wide, more) +
    `<path d="M${dx},${dy} L${bx - uy * head * 0.55},${by + ux * head * 0.55} L${bx + uy * head * 0.55},${by - ux * head * 0.55} Z" fill="${color}"/>`;
}

// Arrows from the middle. For c = a + b, a pale b also starts where a ends.
function drawArrows2(step, holder) {
  const { paper } = holder, values = numbersIn(step), things = [drawPaper(paper)];
  const arrows = Object.entries(values).filter(([, v]) => isArrow(v)), used = [];
  for (const [, sum, a, b] of holder.code.matchAll(/^(\w+) = (\w+) \+ (\w+)$/gm)) {
    if (![sum, a, b].every((n) => isArrow(values[n]))) continue;
    things.push(put(`tail-${b}`, paper.x(values[a][0]), paper.y(values[a][1]),
      `<g opacity=".55">${arrowArt(values[b][0] * paper.unit, -values[b][1] * paper.unit, colourFor(holder, b), DASH, 4)}</g>`));
  }
  const pair = holder.angles && [...(holder.lines[step.line - 1] ?? "").matchAll(/(\w+) @ (\w+)/g)][0];
  if (pair && isArrow(values[pair[1]]) && isArrow(values[pair[2]])) {
    const [a, b] = [values[pair[1]], values[pair[2]]].map((v) => Math.atan2(v[1], v[0]));
    let turn = b - a;
    if (turn > Math.PI) turn -= 2 * Math.PI;
    if (turn < -Math.PI) turn += 2 * Math.PI;
    const at = (angle, r) => `${paper.x(0) + r * Math.cos(angle)},${paper.y(0) - r * Math.sin(angle)}`;
    const middle = at(a + turn / 2, 72).split(",").map(Number);
    things.push(put("angle", 0, 0, `<path d="M${paper.x(0)},${paper.y(0)} L${at(a, 46)} A46,46 0 0 ${turn > 0 ? 0 : 1} ${at(b, 46)} Z" ` +
      `fill="#ffc53d" opacity=".75"/>${say(middle[0], middle[1] + 6, `${Math.round(Math.abs(turn) * 180 / Math.PI)}°`, 17)}`));
  }
  for (const [name, [vx, vy]] of arrows) {
    const [dx, dy] = [vx * paper.unit, -vy * paper.unit], long = Math.hypot(dx, dy) || 1;
    // Two arrows can end in the same place, so move the second name down.
    const same = used.filter(([x, y]) => Math.abs(x - dx) < 50 && Math.abs(y - dy) < 18).length;
    used.push([dx, dy]);
    const [tx, ty] = [dx + (dx / long) * 16, dy + (dy / long) * 14 + 5 + same * 18];
    things.push(put(`arrow-${name}`, paper.x(0), paper.y(0), arrowArt(dx, dy, colourFor(holder, name)) +
      `<g stroke="#d3f0ea" stroke-width="5" paint-order="stroke">${say(tx, ty, name, 16, colourFor(holder, name), vx < 0 ? "end" : "start")}</g>`));
  }
  return things;
}

function colourFor(holder, name) {
  holder.colours ??= new Map();
  if (!holder.colours.has(name)) holder.colours.set(name, MATHS_COLOURS[holder.colours.size % MATHS_COLOURS.length]);
  return holder.colours.get(name);
}

// A shape is a grid with its x values on top and its y values below.
function drawShapes(step, holder) {
  const { paper } = holder, values = numbersIn(step), things = [drawPaper(paper)];
  const shapes = Object.entries(values).filter(([, v]) => isShape(v));
  shapes.forEach(([name, [xs, ys]], n) => {
    const color = colourFor(holder, name), newest = n === shapes.length - 1;
    const corners = xs.map((x, i) => `${paper.x(x)},${paper.y(ys[i])}`).join(" ");
    const [mx, my] = [xs, ys].map((list) => list.reduce((a, b) => a + b, 0) / list.length);
    things.push(put(`shape-${name}`, 0, 0, `<g opacity="${newest ? 1 : 0.45}"><polygon points="${corners}" fill="${color}" fill-opacity=".3" stroke="${color}" stroke-width="4" stroke-linejoin="round"/></g>`));
    things.push(put(`word-${name}`, paper.x(mx), paper.y(my) + 6, `<g stroke="#e8f8f4" stroke-width="5" paint-order="stroke">${say(0, 0, name, 16, color)}</g>`));
    xs.forEach((x, i) => {
      const corner = put(`corner-${name}-${i}`, paper.x(x), paper.y(ys[i]), ball(0, 0, 8, MATHS_COLOURS[i + 1]));
      const source = holder.code.match(new RegExp(`^${name} = .*@ (\\w+)$`, "m"))?.[1];
      corner.from = source && `corner-${source}-${i}`;
      things.push(corner);
    });
  });
  for (const thing of drawArrows2(step, holder).slice(1)) things.push(thing);
  return things;
}

// ---------- the hill: y = x * x, with a ball and a slope line ----------

function setUpHill(holder, steps) {
  const xs = steps.map((s) => Math.abs(numbersIn(s).x ?? 0));
  holder.wide = Math.max(3, ...xs) + 1.2;
}
function drawHill(step, holder) {
  const { x, step: gap, there, slope } = numbersIn(step), far = holder.wide;
  const px = (v) => W / 2 + (v / far) * (W / 2 - 14), py = (v) => H - 28 - (v / far ** 2) * (H - 50);
  const curve = Array.from({ length: 61 }, (_, i) => (i / 30 - 1) * far).map((v) => `${px(v)},${py(v * v)}`).join(" ");
  const things = [put("hill", 0, 0, `<polyline points="${curve}" fill="none" stroke="#2b8a3e" stroke-width="5"/>` +
    mline(px(-far), py(0), px(far), py(0), GREY, 2) +
    Array.from({ length: 2 * Math.floor(far) + 1 }, (_, i) => i - Math.floor(far)).map((v) => say(px(v), H - 8, v, 14, GREY)).join(""))];
  if (x === undefined) return things;
  const near = gap !== undefined && there !== undefined && Math.abs(there - (x + gap) ** 2) < 0.01;
  // Once the ball has rolled on, an old slope is no longer true, so don't draw it.
  if (slope !== undefined && Math.abs(slope - 2 * x) <= (gap ?? 0) + 0.02) {
    // The line leans as much as the slope says: along 1, up by `slope`.
    const reach = 1.1, y = x * x;
    things.push(put("slope", 0, 0, mline(px(x - reach), py(y - slope * reach), px(x + reach), py(y + slope * reach), "#e8590c", 5) +
      say(x < 0 ? 24 : W - 24, 28, `slope ${neat(slope)}`, 20, "#e8590c", x < 0 ? "start" : "end")));
  }
  if (near && gap >= 0.05) {
    things.push(put("second", px(x + gap), py((x + gap) ** 2), ball(0, 0, 8, "#ffc53d")));
    things.push(put("stairs", 0, 0, mline(px(x), py(x * x), px(x + gap), py(x * x), INK, 2.5, DASH) +
      mline(px(x + gap), py(x * x), px(x + gap), py((x + gap) ** 2), INK, 2.5, DASH)));
  }
  things.push(put("ball", px(x), py(x * x), ball(0, 0, 12, "#ff7f6b")));
  things.push(put("where", px(x), py(x * x) - 22, `<g stroke="#d3f0ea" stroke-width="5" paint-order="stroke">${say(0, 0, `x = ${neat(x)}`, 16)}</g>`));
  return things;
}

// ---------- the chain of machines, with slopes flowing back ----------

function setUpChain(holder) {
  holder.nodes = ["x", "a", "b", "c"].filter((n) => new RegExp(`^${n} = `, "m").test(holder.code));
}
function drawChain(step, holder) {
  const values = numbersIn(step), { nodes } = holder, gap = W / nodes.length;
  const at = (i) => gap * (i + 0.5), things = [];
  nodes.forEach((name, i) => {
    const known = values[name] !== undefined, rule = holder.code.match(new RegExp(`^${name} = (.*)$`, "m"))[1];
    if (i) things.push(put(`belt-${name}`, 0, 0, `<g opacity="${known ? 1 : 0.3}">${mline(at(i - 1) + 44, 100, at(i) - 52, 100, INK, 4)}` +
      `<path d="M${at(i) - 46},100 l-12,-8 v16 Z" fill="${INK}"/></g>${say((at(i - 1) + at(i)) / 2, 40, rule, 16, GREY)}`));
    things.push(put(`node-${name}`, at(i), 100, `<g opacity="${known ? 1 : 0.35}">${box(-42, -34, 84, 68, known ? "#ffe08a" : "#e6eaf2", 12)}` +
      `${say(0, -10, name, 16, GREY)}${say(0, 18, known ? neat(values[name]) : "?", 24)}</g>`));
  });
  for (const [name, value] of Object.entries(values)) {
    const [, end, start] = name.match(/^(\w)_per_(\w)$/) || [];
    const [from, to] = [nodes.indexOf(end), nodes.indexOf(start)];
    if (from < 0 || to < 0) continue;
    const next = from - to === 1, y = next ? 172 : 236;
    things.push(put(`back-${name}`, 0, 0, `<path d="M${at(from) - 8},140 V${y} H${at(to) + 8} V146" fill="none" stroke="#e8590c" stroke-width="4" stroke-linejoin="round"/>` +
      `<path d="M${at(to) + 8},138 l-8,13 h16 Z" fill="#e8590c"/>` +
      `<g stroke="#d3f0ea" stroke-width="6" paint-order="stroke">${say((at(from) + at(to)) / 2, y + 24, `× ${neat(value)}`, 20, "#e8590c")}</g>`));
  }
  return things;
}

// ---------- 100 robots, for chances ----------

function drawRobots(step) {
  const v = numbersIn(step), things = [], size = 28, left = 40;
  const share = v.red !== undefined || v.tall !== undefined;
  const words = [];
  for (let i = 0; i < 100; i += 1) {
    const row = Math.floor(i / 10), column = i % 10;
    let fill = "#c5d3e8", ring = false, pale = false, big = false;
    if (share) {
      if (v.red !== undefined && column < v.red * 10) fill = "#ff7f6b";
      big = v.tall !== undefined && row < v.tall * 10;
      pale = v.both !== undefined && !(big && fill === "#ff7f6b");
    } else {
      const bad = i < (v.broken ?? 0), k = i - (v.broken ?? 0);
      if (bad) fill = "#ff7f6b";
      ring = bad ? i < (v.caught ?? 0) : k < (v.mistakes ?? 0) && k >= 0;
      pale = v.rings !== undefined && !ring;
    }
    if (v.robots === undefined && !share) continue;
    things.push(put(`robot-${i}`, left + column * size, 10 + row * size, `<g opacity="${pale ? 0.22 : 1}">` +
      `<rect x="3" y="${big ? 1 : 7}" width="${size - 7}" height="${big ? size - 4 : size - 10}" rx="5" fill="${fill}" stroke="${INK}" stroke-width="1.5"/>` +
      `<circle cx="10" cy="${big ? 10 : 15}" r="2" fill="${INK}"/><circle cx="17" cy="${big ? 10 : 15}" r="2" fill="${INK}"/>` +
      `${ring ? `<circle cx="${size - 5}" cy="6" r="6" fill="#ffc53d" stroke="${INK}" stroke-width="1.5"/>` : ""}</g>`));
  }
  if (share) {
    if (v.red !== undefined) words.push(["#ff7f6b", `red: ${neat(v.red * 100)} of 100`]);
    if (v.tall !== undefined) words.push(["#c5d3e8", `tall: ${neat(v.tall * 100)} of 100`]);
    if (v.both !== undefined) words.push(["#ff7f6b", `red and tall: ${neat(v.both * 100)} of 100`]);
  } else {
    if (v.broken !== undefined) words.push(["#ff7f6b", `broken: ${v.broken}`]);
    if (v.fine !== undefined) words.push(["#c5d3e8", `fine: ${v.fine}`]);
    if (v.caught !== undefined || v.mistakes !== undefined) words.push(["#ffc53d", "yellow light: the alarm rings"]);
    if (v.rings !== undefined) words.push(["#ffc53d", `the alarm rings for ${v.rings}`]);
  }
  words.forEach(([color, text], i) => things.push(put(`word-${i}`, 352, 40 + i * 34, ball(0, 0, 9, color) + say(20, 6, text, 17, INK, "start"))));
  if (!things.length) things.push(put("none", W / 2, H / 2, say(0, 0, "No robots yet", 18, GREY)));
  return things;
}

// ---------- dots around their average ----------

function setUpSpread(holder, steps) {
  const all = steps.flatMap((s) => numbersIn(s).times ?? []);
  holder.from = Math.min(...all) - 3;
  holder.to = Math.max(...all) + 3;
}
function drawSpread(step, holder) {
  const { times, average, away, spread, odd } = numbersIn(step), things = [];
  if (!times) return [put("none", W / 2, H / 2, say(0, 0, "No numbers yet", 18, GREY))];
  const x = (v) => 20 + ((v - holder.from) / (holder.to - holder.from)) * (W - 40), floor = H - 34;
  if (spread !== undefined) {
    things.push(put("band2", 0, 0, `<rect x="${x(average - 2 * spread)}" y="24" width="${x(average + 2 * spread) - x(average - 2 * spread)}" height="${floor - 24}" fill="#ffe9ae"/>`));
    things.push(put("band1", 0, 0, `<rect x="${x(average - spread)}" y="24" width="${x(average + spread) - x(average - spread)}" height="${floor - 24}" fill="#ffd166"/>` +
      say(x(average + 2 * spread) - 4, 18, "2 spreads away", 14, GREY, "end")));
  }
  const gap = Math.ceil((holder.to - holder.from) / 12), marks = [];
  for (let v = Math.ceil(holder.from); v <= holder.to; v += gap) marks.push(say(x(v), H - 10, v, 14, GREY));
  things.push(put("axis", 0, 0, mline(12, floor, W - 12, floor, INK, 3) + marks.join("")));
  if (average !== undefined) {
    things.push(put("average", 0, 0, mline(x(average), 24, x(average), floor, "#2447d8", 4) + say(x(average), 18, `average ${neat(average)}`, 15, "#2447d8")));
  }
  const high = (floor - 44) / times.length;
  times.forEach((time, i) => {
    const y = 40 + high * i, strange = Array.isArray(odd) && odd.includes(time);
    if (away && Math.abs(time - average) > 0.01) things.push(put(`away-${i}`, 0, 0, mline(x(average), y, x(time), y, "#e8590c", 3)));
    things.push(put(`dot-${i}`, x(time), y, ball(0, 0, 10, strange ? "#ff4d3d" : "#7cc55b") + (time < average ? say(-16, 5, time, 14, INK, "end") : say(16, 5, time, 14, INK, "start"))));
  });
  return things;
}

// ---------- joining it all together ----------

const MATHS = {
  "45-treasure-walk": { draw: drawArrows2, setUp: setUpPaper },
  "46-taste-match": { draw: drawArrows2, setUp: setUpPaper, angles: true },
  "47-shape-shifter": { draw: drawShapes, setUp: setUpPaper },
  "48-hill-walk": { draw: drawHill, setUp: setUpHill },
  "49-machine-chain": { draw: drawChain, setUp: setUpChain },
  "50-robot-alarm": { draw: drawRobots, setUp: () => {} },
  "51-odd-one-out": { draw: drawSpread, setUp: setUpSpread },
};

function setUpMaths(holder, id, { steps, code }) {
  const { draw, setUp, angles, spec } = MATHS[id];
  Object.assign(holder, { map: draw, angles, spec, code, lines: code.split("\n"), view: `0 0 ${W} ${H}` });
  setUp(holder, steps);
}

// Small pictures for the level list: the numbers, and a bit of code if the picture needs it.
const MATHS_SAMPLES = {
  "45-treasure-walk": [{ walk: [3, 1], swim: [1, 2], place: [4, 3] }, "place = walk + swim"],
  "46-taste-match": [{ you: [4, 1], ana: [3, 3] }, "you @ ana"],
  "47-shape-shifter": [{ sail: [[0, 2, 0], [0, 0, 1]], turned: [[0, 0, -1], [0, 2, 0]] }, ""],
  "48-hill-walk": [{ x: 2, slope: 4 }, ""],
  "49-machine-chain": [{ x: 2, a: 6, b: 7, c_per_b: 14, b_per_a: 1 }, "x = 2\na = 3 * x\nb = a + 1\nc = b ** 2"],
  "50-robot-alarm": [{ robots: 100, broken: 10, caught: 8, mistakes: 9 }, ""],
  "51-odd-one-out": [{ times: [20, 22, 18, 21, 36], average: 23.4, spread: 6.4, odd: [36] }, ""],
};
function drawMathsSample(holder, id) {
  const [numbers, code, more] = MATHS_SAMPLES[id], vars = {}, heap = {};
  Object.entries(numbers).forEach(([name, value], i) => {
    vars[name] = Array.isArray(value) ? { ref: i + 1 } : { type: "float", text: String(value) };
    if (Array.isArray(value)) {
      heap[i + 1] = { kind: "array", cells: value.flat().map(String),
        shape: Array.isArray(value[0]) ? [value.length, value[0].length] : [value.length] };
    }
  });
  const step = { frames: [{ vars }], heap, line: 1, ...more };
  setUpMaths(holder, id, { steps: [step], code });
  holder.view = `-64 0 768 ${H}`; // the same shape as the other small pictures
  drawWorld(holder, id, step);
}
