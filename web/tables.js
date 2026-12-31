// THE TABLE MAP: draws pandas tables.
// All pandas levels share this picture. The recorder tells us what the next line
// will do: which cells it picks (they light up), which group each row is in
// (one colour per group), and which rows of two tables belong together.

const TABLE_INK = "#55627d";
const GROUP_COLOURS = ["#9fd0ff", "#ffc9a3", "#c3e8a8", "#dcc8ff", "#ffe08a", "#ffc4dd"];

const tablesIn = (step) => {
  const found = new Map(); // two names can point at one table, so group by id
  for (const [name, value] of Object.entries(step.frames.at(-1).vars)) {
    const thing = step.heap[value.ref];
    if (thing?.kind !== "table" || !thing.rows) continue;
    if (found.has(value.ref)) found.get(value.ref).names.push(name);
    else found.set(value.ref, { id: value.ref, names: [name], ...thing });
  }
  return [...found.values()];
};
const usesTables = (steps) => steps.some((step) => tablesIn(step).length);

// Place the tables from left to right, and start a new line when one is full.
function placeTables(step, size) {
  const high = size * 1.75, letter = size * 0.62;
  let x = 8, y = 0, tallest = 0, widest = 0;
  const blocks = tablesIn(step).map((table) => {
    const wide = (texts) => Math.max(...texts.map((t) => t.length), 1) * letter + size * 1.1;
    const labels = wide(table.index);
    const columns = table.columns.map((name, c) => wide([name, ...table.rows.map((row) => row[c])]));
    const title = `${table.names.join(" = ")} ${shapeText(table.shape)}`;
    const all = Math.max(labels + columns.reduce((a, b) => a + b, 0), title.length * (size + 1) * 0.56);
    if (x + all > 634 && x > 8) { x = 8; y += tallest; tallest = 0; }
    const block = { table, title, labels, columns, x, y: y + size * 1.5 };
    x += all + 20;
    widest = Math.max(widest, x);
    tallest = Math.max(tallest, (table.rows.length + (table.shape.length === 2)) * high + size * 2.2);
    return block;
  });
  return { blocks, high: y + tallest, wide: widest };
}

// Pick one text size for the whole recording, so the picture doesn't jump.
function setUpTables(holder, steps) {
  const highest = (size) => Math.max(...steps.map((step) => placeTables(step, size).high));
  const widest = (size) => Math.max(...steps.map((step) => placeTables(step, size).wide));
  holder.map = tableMap;
  holder.size = [16, 15, 14, 13, 12, 11].find((size) => highest(size) <= 370 && widest(size) <= 660) ?? 10;
  holder.view = `0 0 640 ${Math.max(90, highest(holder.size) + 4)}`;
}

// The colour of each row: by its group, or by its partner in the other table.
function rowColours(step, table) {
  const { groups, match } = step;
  if (groups && table.names.includes(groups.name)) {
    return groups.codes.map((code) => GROUP_COLOURS[code % GROUP_COLOURS.length]);
  }
  if (!match) return null;
  const side = table.names.includes(match.left) ? 0 : table.names.includes(match.right) ? 1 : null;
  if (side === null) return null;
  // Rows that share a partner get the same colour. No partner means grey.
  const colours = new Map();
  for (const [left, right] of match.pairs) {
    const known = colours.get(`0-${left}`) ?? colours.get(`1-${right}`) ??
      GROUP_COLOURS[new Set(colours.values()).size % GROUP_COLOURS.length];
    colours.set(`0-${left}`, known);
    colours.set(`1-${right}`, known);
  }
  return table.rows.map((_, r) => colours.get(`${side}-${r}`) ?? "#d5dae4");
}

function tableMap(step, holder) {
  const { size, last } = holder, high = size * 1.75;
  const known = new Map((last ? tablesIn(last) : []).map((t) => [t.id, t]));
  const things = [];
  for (const { table, title, labels, columns, x, y } of placeTables(step, size).blocks) {
    const picked = new Set(table.names.flatMap((n) => step.picks?.[n] ?? []));
    const dim = picked.size > 0 && picked.size < table.size;
    const colours = rowColours(step, table), old = known.get(table.id);
    const middle = high / 2 + size * 0.36;
    things.push(put(`title-${table.id}`, x, y - size * 0.4, say(0, 0, title, size + 1, INK, "start")));
    const top = y, body = table.shape.length === 2 ? y + high : y; // a single column has no header
    let left = x + labels;
    // The row labels are only text, because they aren't a column.
    table.index.forEach((label, r) => things.push(put(`label-${table.id}-${r}`, x, body + r * high,
      say(labels - size * 0.5, middle, label, size, TABLE_INK, "end"))));
    table.columns.forEach((name, c) => {
      const wide = columns[c], x0 = left;
      left += wide;
      if (table.shape.length === 2) {
        things.push(put(`head-${table.id}-${name}`, x0, top, `<rect width="${wide}" height="${high}" fill="${INK}" stroke="${INK}"/>` +
          say(wide / 2, middle, name, size, "#fff")));
      }
      table.rows.forEach((row, r) => {
        const text = row[c], lit = dim && picked.has(r * table.columns.length + c);
        const was = old && old.rows[r]?.[old.columns.indexOf(name)];
        const fill = text === "NaN" ? "#ffcdc7" : text === "True" ? "#a9dd90" : text === "False" ? "#e6eaf2"
          : colours ? colours[r] : "#fff";
        const art = `<g opacity="${dim && !lit ? 0.45 : 1}"><rect width="${wide}" height="${high}" fill="${fill}" ` +
          `stroke="${INK}" stroke-width="1"/>${old && was !== text ? `<rect x="2" y="2" width="${wide - 4}" height="${high - 4}" fill="none" stroke="${INK}" stroke-width="2.5"/>` : ""}` +
          `${lit ? `<rect x="1.5" y="1.5" width="${wide - 3}" height="${high - 3}" fill="none" stroke="${ACTION}" stroke-width="3"/>` : ""}` +
          `${say(wide / 2, middle, text, size, text === "NaN" ? "#a3261b" : INK)}</g>`;
        const thing = put(`cell-${table.id}-${r}-${name}`, x0, body + r * high, art);
        thing.from = old ? null : cameFromRow(last, table, r, c);
        things.push(thing);
      });
    });
  }
  if (!things.length) things.push(put("none", 320, 50, say(0, 0, "No tables yet", 16, TABLE_INK)));
  holder.last = step;
  return things;
}

// A new table's cells fly out of the cells they were made from.
function cameFromRow(last, table, r, c) {
  if (!last) return null;
  const vars = last.frames.at(-1).vars, tableOf = (name) => last.heap[vars[name].ref];
  const cellOf = (name, row, column) => `cell-${vars[name].ref}-${row}-${column}`;
  const { match, groups, picks = {} } = last, column = table.columns[c];
  if (match?.from.length === table.rows.length) {
    const row = match.from[r];
    if (tableOf(match.left).columns.includes(column)) return cellOf(match.left, row, column);
    const partners = match.pairs.filter(([left]) => left === row);
    const partner = partners[r - match.from.indexOf(row)];
    return partner ? cellOf(match.right, partner[1], column) : null;
  }
  if (groups && new Set(groups.codes).size === table.rows.length) {
    const source = tableOf(groups.name);
    return cellOf(groups.name, groups.codes.indexOf(r), source.columns.includes(column) ? column : source.columns.at(-1));
  }
  for (const [name, cells] of Object.entries(picks)) {
    if (cells.length !== table.rows.length * table.columns.length) continue;
    const { columns } = tableOf(name), cell = cells[r * table.columns.length + c];
    return cellOf(name, Math.floor(cell / columns.length), columns[cell % columns.length]);
  }
  return null;
}

// Small pictures for the level list: {name: {column: [values]}}
function sampleTables(tables, more = {}) {
  const vars = {}, heap = {};
  Object.entries(tables).forEach(([name, table], i) => {
    const columns = Object.keys(table), size = table[columns[0]].length;
    vars[name] = { ref: i + 1 };
    heap[i + 1] = { kind: "table", columns, shape: [size, columns.length], size: size * columns.length,
      index: [...Array(size).keys()].map(String),
      rows: [...Array(size).keys()].map((r) => columns.map((c) => String(table[c][r]))) };
  });
  return { frames: [{ vars }], heap, ...more };
}
const TABLE_SAMPLES = {
  "32-menu-board": sampleTables({ menu: { food: ["soup", "cake", "tea"], price: [4, 3, 2] } }),
  "33-pet-finder": sampleTables({ pets: { name: ["Rex", "Tom", "Kiki"], age: [5, 3, 1] } }, { picks: { pets: [2, 3] } }),
  "34-house-hunt": sampleTables({ homes: { town: ["Rome", "Oslo", "Lima"], price: [150, 320, 180] } }, { picks: { homes: [0, 1, 4, 5] } }),
  "35-corner-shop": sampleTables({ shop: { price: [2, 5, 9], amount: [6, 1, 3], cost: [12, 5, 27] } }, { picks: { shop: [2, 5, 8] } }),
  "36-weather-gaps": sampleTables({ diary: { day: ["mon", "tue", "wed"], temp: [20, "NaN", 23], rain: [0, 5, "NaN"] } }),
  "37-team-totals": sampleTables({ games: { team: ["red", "blue", "red"], points: [4, 7, 5] } }, { groups: { name: "games", codes: [1, 0, 1] } }),
  "38-matching-game": sampleTables({ people: { id: [1, 2], name: ["ana", "ben"] }, orders: { id: [2, 1], item: ["cup", "pen"] } },
    { match: { left: "orders", right: "people", pairs: [[0, 1], [1, 0]], from: [0, 1] } }),
  "39-messy-shop": sampleTables({ sales: { item: ["Tea ", "tea", "CAKE"], sold: [3, 4, "NaN"] } }),
};

function drawTableSample(holder, id) {
  const step = TABLE_SAMPLES[id];
  Object.assign(holder, { map: tableMap, size: 16 });
  const { high, wide } = placeTables(step, 16);
  const width = Math.max(wide, high * 2.56) + 10, height = width / 2.56;
  holder.view = `${(wide - 12 - width) / 2} ${(high - height) / 2} ${width} ${height}`;
  drawWorld(holder, id, step);
}
