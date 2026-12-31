// THE ARRAY MAP: draws NumPy arrays as coloured cells.
// All NumPy levels share this picture. The recorder tells us three things about
// the line that is about to run: which cells it picks (they light up), which
// arrays stretch (pale copies appear), and which way an axis goes (arrows).

const ACTION = "#2447d8";
const arraysIn = (step) => {
  const found = new Map(); // two names can point at one array, so group by id
  for (const [name, value] of Object.entries(step.frames.at(-1).vars)) {
    const thing = step.heap[value.ref];
    if (thing?.kind !== "array" || !thing.cells) continue;
    if (found.has(value.ref)) found.get(value.ref).names.push(name);
    else found.set(value.ref, { id: value.ref, names: [name], ...thing });
  }
  return [...found.values()];
};
const usesArrays = (steps) => steps.some((step) => arraysIn(step).length);
const gridOf = (shape) => (shape.length === 2 ? shape : [1, shape[0] ?? 1]);
const shapeText = (shape) => `(${shape.join(", ")}${shape.length === 1 ? "," : ""})`;

// Place the arrays from left to right, and start a new line when one is full.
function placeArrays(step, cell) {
  let x = 10, y = 0, tallest = 0;
  const blocks = arraysIn(step).map((array) => {
    const [rows, columns] = gridOf(array.shape);
    const target = array.names.map((n) => step.stretch?.[n]).find(Boolean);
    const [allRows, allColumns] = target ? gridOf(target) : [rows, columns];
    const label = `${array.names.join(" = ")} ${shapeText(array.shape)}`;
    const wide = Math.max(allColumns * cell, label.length * 8);
    if (x + wide > 635 && x > 10) { x = 10; y += tallest; tallest = 0; }
    const block = { array, label, rows, columns, allRows, allColumns, x, y: y + 26 };
    x += wide + 26;
    tallest = Math.max(tallest, allRows * cell + 40);
    return block;
  });
  return { blocks, high: y + tallest, wide: x };
}

// Pick one cell size for the whole recording, so the picture doesn't jump.
function setUpArrays(holder, steps) {
  const highest = (cell) => Math.max(...steps.map((step) => placeArrays(step, cell).high));
  holder.map = arrayMap;
  holder.cell = [46, 40, 34, 28, 24].find((cell) => highest(cell) <= 270) ?? 20;
  holder.view = `0 0 640 ${Math.max(90, highest(holder.cell) + 4)}`;
}

// Low numbers are pale and high numbers are strong. In a photo, 0 is black.
function cellColour(text, low, high, photo) {
  if (text === "True") return ["#7cc55b", INK];
  if (text === "False") return ["#e6eaf2", "#55627d"];
  const n = Number(text);
  if (photo) {
    const light = Math.max(0, Math.min(255, Math.round(n)));
    return [`rgb(${light},${light},${light})`, light > 120 ? INK : "#fff"];
  }
  const part = high > low ? (n - low) / (high - low) : 0.4;
  const mix = (a, b) => Math.round(a + (b - a) * part);
  return [`rgb(${mix(255, 255)},${mix(244, 150)},${mix(214, 92)})`, INK];
}

function arrayMap(step, holder) {
  const { cell } = holder, last = holder.last;
  const { blocks } = placeArrays(step, cell);
  const things = [], known = new Set(last ? arraysIn(last).map((a) => a.id) : []);
  for (const { array, label, rows, columns, allRows, allColumns, x, y } of blocks) {
    const numbers = array.cells.map(Number).filter((n) => !Number.isNaN(n));
    const low = Math.min(...numbers), high = Math.max(...numbers);
    const picked = array.names.map((n) => step.picks?.[n]).find(Boolean);
    const dim = picked && new Set(picked).size < array.cells.length;
    things.push(put(`name-${array.id}`, x, y - 8, say(0, 0, label, 15, INK, "start")));
    for (let r = 0; r < allRows; r += 1) {
      for (let c = 0; c < allColumns; c += 1) {
        const i = (r % rows) * columns + (c % columns), text = array.cells[i];
        const copyOf = r >= rows || c >= columns;
        const [fill, ink] = cellColour(text, low, high, holder.photo);
        const lit = dim && !copyOf && picked.includes(i);
        const size = Math.min(17, cell * 0.42, (cell * 1.55) / text.length);
        const art = `<g opacity="${copyOf ? 0.4 : dim && !lit ? 0.45 : 1}">` +
          `<rect x="1" y="1" width="${cell - 2}" height="${cell - 2}" rx="5" fill="${fill}" stroke="${lit ? ACTION : INK}" ` +
          `stroke-width="${lit ? 4 : 1.5}" ${copyOf ? 'stroke-dasharray="4 3"' : ""}/>` +
          `${say(cell / 2, cell / 2 + size * 0.36, text, size, ink)}</g>`;
        const thing = put(copyOf ? `copy-${array.id}-${r}-${c}` : `cell-${array.id}-${i}`, x + c * cell, y + r * cell, art);
        thing.from = copyOf ? `cell-${array.id}-${i}` : known.has(array.id) ? null : cameFromCell(last, array, i);
        things.push(thing);
      }
    }
    if (step.axis && array.names.includes(step.axis.name)) {
      things.push(put("axis", x, y, axisArrows(step.axis.axis, rows, columns, cell)));
    }
  }
  if (!blocks.length) things.push(put("none", 320, 50, say(0, 0, "No arrays yet", 16, "#55627d")));
  holder.last = step;
  return things;
}

// A new array's cells fly out of the cells they were made from.
function cameFromCell(last, array, i) {
  if (!last) return null;
  const vars = last.frames.at(-1).vars;
  for (const [name, picked] of Object.entries(last.picks || {})) {
    if (picked.length === array.cells.length) return `cell-${vars[name].ref}-${picked[i]}`;
  }
  if (last.axis) {
    const { ref } = vars[last.axis.name], [, columns] = gridOf(last.heap[ref].shape);
    return `cell-${ref}-${last.axis.axis === 0 ? i : i * columns + columns - 1}`;
  }
  return null;
}

function axisArrows(axis, rows, columns, cell) {
  const lines = [];
  for (let i = 0; i < (axis === 0 ? columns : rows); i += 1) {
    const middle = i * cell + cell - 7;
    lines.push(axis === 0
      ? `M${middle},6 V${rows * cell - 6} l-5,-7 m5,7 l5,-7`
      : `M6,${middle} H${columns * cell - 6} l-7,-5 m7,5 l-7,5`);
  }
  return `<path d="${lines.join(" ")}" fill="none" stroke="${ACTION}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
}

// Small pictures for the level list.
function sampleArrays(arrays, more = {}) {
  const vars = {}, heap = {};
  Object.entries(arrays).forEach(([name, rows], i) => {
    vars[name] = { ref: i + 1 };
    heap[i + 1] = { kind: "array", cells: rows.flat().map(String),
      shape: Array.isArray(rows[0]) ? [rows.length, rows[0].length] : [rows.length] };
  });
  return { frames: [{ vars }], heap, ...more };
}
const ARRAY_SAMPLES = {
  "24-number-train": sampleArrays({ speeds: [4, 7, 2, 9] }),
  "25-seat-picker": sampleArrays({ cinema: [[10, 11, 12, 13], [20, 21, 22, 23], [30, 31, 32, 33]] }, { picks: { cinema: [6, 7, 10, 11] } }),
  "26-gold-sieve": sampleArrays({ stones: [3, 12, 7, 20], big: ["False", "True", "False", "True"] }),
  "27-price-machine": sampleArrays({ prices: [4, 10, 6], amounts: [2, 1, 3] }),
  "28-stretchy-dough": sampleArrays({ row: [10, 20, 30] }, { stretch: { row: [3, 3] } }),
  "29-score-board": sampleArrays({ scores: [[5, 9, 4], [8, 2, 6]] }, { axis: { name: "scores", axis: 0 } }),
  "30-tile-shuffle": sampleArrays({ grid: [[0, 1, 2], [3, 4, 5]], flipped: [[0, 3], [1, 4], [2, 5]] }),
  "31-photo-filter": sampleArrays({ photo: [[200, 0, 0, 0], [200, 0, 0, 0], [200, 0, 0, 0], [200, 200, 200, 0]] }),
};

function drawArraySample(holder, id) {
  const step = ARRAY_SAMPLES[id];
  Object.assign(holder, { map: arrayMap, cell: 40, photo: id === "31-photo-filter" });
  const { high, wide } = placeArrays(step, 40);
  const width = Math.max(wide, high * 2.56) + 10, height = width / 2.56;
  holder.view = `${(wide - 16 - width) / 2} ${(high - height) / 2} ${width} ${height}`;
  drawWorld(holder, id, step);
}
