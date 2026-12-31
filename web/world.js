// THE WORLDS: one living picture per level, drawn from the real variables.
//
// Each world is a function. It gets the variables at this step and returns a
// list of things to draw. Things made with put() have a name (key), so when a
// thing moves or grows between two steps, renderWorld() animates it.

const INK = "#17223b";
const COLORS = ["#ff7f6b", "#2fb6a8", "#ffc53d", "#8b7cf0", "#4f9df5", "#f58fc0", "#7cc55b", "#f2994a"];
const colorOf = (n) => COLORS[Math.abs(Number(n) || 0) % COLORS.length];
const safe = (t) => String(t).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

// ---------- drawing helpers ----------

const put = (key, x, y, art, scale = 1) => ({ key, x, y, art, scale });
const say = (x, y, text, size = 18, color = INK, anchor = "middle") =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${color}" text-anchor="${anchor}">${safe(text)}</text>`;
const box = (x, y, w, h, fill, r = 8) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${INK}" stroke-width="3"/>`;
const ball = (x, y, r, fill) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${INK}" stroke-width="3"/>`;
const shape = (d, fill) =>
  `<path d="${d}" fill="${fill}" stroke="${INK}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`;
const eyes = (x, y, gap = 9, r = 5) =>
  [-gap, gap].map((d) => `<circle cx="${x + d}" cy="${y}" r="${r}" fill="#fff"/><circle cx="${x + d + 1}" cy="${y + 1}" r="${r / 2}" fill="${INK}"/>`).join("");

function person(color, name = "") {
  return shape("M-22,0 q0,-46 22,-46 q22,0 22,46 z", color) + ball(0, -60, 18, "#ffd9b8") +
    `<circle cx="-6" cy="-62" r="2.5" fill="${INK}"/><circle cx="6" cy="-62" r="2.5" fill="${INK}"/>` +
    shape("M-6,-53 q6,5 12,0", "none") + (name ? say(0, 22, name) : "");
}

function item(name) {
  const art = {
    gem: shape("M-13,-6 L-7,-14 L7,-14 L13,-6 L0,13 Z", "#4fd0e8"),
    coin: ball(0, 0, 13, "#ffc53d") + say(0, 6, "1", 15),
    key: ball(-7, 0, 7, "#ffc53d") + shape("M0,0 H15 M10,0 V7 M15,0 V7", "none"),
    map: shape("M-14,-9 L-5,-13 L5,-9 L14,-13 V9 L5,13 L-5,9 L-14,13 Z", "#f3e0b5"),
    rope: ball(0, 0, 12, "#c98f55") + ball(0, 0, 5, "#fff"),
    lamp: shape("M-9,-5 H9 L6,13 H-6 Z", "#ffc53d") + shape("M-6,-5 q6,-14 12,0", "none"),
    food: shape("M-12,3 q0,-14 12,-9 q12,-5 12,9 q-3,12 -12,9 q-9,3 -12,-9", "#ff7f6b") + shape("M0,-6 q1,-7 6,-8", "none"),
  }[name];
  return art || box(-13, -12, 26, 24, "#cfd8e6", 5) + say(0, 6, String(name)[0] || "?", 16);
}

// ---------- the worlds ----------

function bottle(value) {
  return shape("M-9,-62 V-44 Q-30,-32 -30,-12 Q-30,8 0,8 Q30,8 30,-12 Q30,-32 9,-44 V-62 Z", colorOf(value)) +
    box(-12, -72, 24, 12, "#c98f55", 3) + say(0, -8, value, 24);
}

const PLATES = { red: "#ff7f6b", blue: "#4f9df5", green: "#7cc55b", gold: "#ffc53d", pink: "#f58fc0", white: "#ffffff", purple: "#8b7cf0", orange: "#f2994a" };

// A curved arrow between two places, stopping `gap` short of both.
function arrow([x1, y1], [x2, y2], gap) {
  const long = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / long, uy = (y2 - y1) / long;
  const [ax, ay, bx, by] = [x1 + ux * gap, y1 + uy * gap, x2 - ux * gap, y2 - uy * gap];
  const [mx, my] = [(ax + bx) / 2 - uy * 26, (ay + by) / 2 + ux * 26];
  const turn = Math.atan2(by - my, bx - mx), tip = (d) => `${bx - 14 * Math.cos(turn + d)},${by - 14 * Math.sin(turn + d)}`;
  return `<path d="M${ax},${ay} Q${mx},${my} ${bx},${by} M${tip(0.5)} L${bx},${by} L${tip(-0.5)}" fill="none" stroke="#2447d8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`;
}

const WORLDS = {
  "01-potion-swap": ({ v }) => {
    const things = [];
    [["left", 140], ["spare", 320], ["right", 500]].forEach(([name, x]) => {
      things.push(put(`shelf-${name}`, x, 170, box(-60, 0, 120, 14, "#c98f55", 4) + say(0, 44, name, 20)));
      if (name in v) things.push(put(`potion-${name}-${v[name]}`, x, 160, bottle(v[name])));
    });
    if ("total" in v) things.push(put("total", 320, 40, say(0, 0, `total is ${v.total}`, 20)));
    return things;
  },

  "02-the-bouncer": ({ v }) => {
    const things = [
      put("door", 520, 200, box(-50, -170, 100, 170, "#8b7cf0") + ball(-32, -80, 5, "#ffc53d") + say(0, -130, "CLUB", 22, "#fff")),
      put("bouncer", 420, 200, person("#17223b"), 1.35)];
    if ("age" in v) {
      things.push(put("guest", 200, 200, person("#ff7f6b") + (v.vip ? shape("M-16,-76 L-18,-96 L-7,-86 L0,-100 L7,-86 L18,-96 L16,-76 Z", "#ffc53d") : ""),
        Math.min(1.35, 0.75 + v.age / 40)));
      things.push(put("age", 85, 190, box(-52, -30, 104, 40, "#fff") + say(0, -3, `age ${v.age}`, 20)));
    }
    if ("price" in v) things.push(put(`price-${v.price}`, 310, 60, box(-58, -26, 116, 46, "#ffc53d") + say(0, 5, `price ${v.price}`, 20)));
    if ("can_drink" in v) things.push(put("drink", 310, 120, say(0, 0, v.can_drink ? "Drinks: yes" : "Drinks: no", 18)));
    return things;
  },

  "03-coin-counter": ({ v }) => {
    const things = [put("belt", 180, 120, box(-150, 0, 300, 20, "#8391ab", 10) + [-120, -60, 0, 60, 120].map((x) => ball(x, 10, 5, "#fff")).join(""))];
    if ("coin" in v) things.push(put(`coin-${v.coin}`, 270, 92, ball(0, 0, 26, v.coin >= 5 ? "#ffc53d" : "#e6eaf2") + say(0, 8, v.coin, 24)));
    if ("total" in v) {
      const full = Math.min(110, v.total * 4.5);
      things.push(put("jar", 440, 200, box(-55, -130, 110, 130, "#fff", 16)));
      things.push(put("gold", 440, 196, `<rect x="-50" y="${-full}" width="100" height="${full}" rx="10" fill="#ffc53d"/>`));
      things.push(put("total", 440, 230, say(0, 0, `total ${v.total}`, 20)));
    }
    if ("big" in v) things.push(put("big", 565, 120, say(0, 0, v.big, 40) + say(0, 28, "big coins", 16)));
    return things;
  },

  "04-shrink-ray": ({ v }) => {
    const things = [put("ray", 120, 170, box(-50, -26, 90, 34, "#4f9df5") + box(38, -20, 26, 22, "#ff7f6b", 4) + box(-34, 8, 20, 32, "#4f9df5", 4))];
    if ("size" in v) {
      things.push(put("monster", 430, 205, shape("M-60,0 Q-70,-110 0,-115 Q70,-110 60,0 L40,-14 L20,0 L0,-14 L-20,0 L-40,-14 Z", "#7cc55b") +
        shape("M-34,-104 L-44,-130 L-18,-112 M34,-104 L44,-130 L18,-112", "#7cc55b") + eyes(0, -72, 20, 12) + shape("M-20,-40 q20,16 40,0", "none"),
        Math.min(1.5, 0.22 + v.size / 45)));
      things.push(put("size", 570, 120, say(0, 0, v.size, 40) + say(0, 28, "size", 16)));
    }
    if ("zaps" in v) things.push(put(`zaps-${v.zaps}`, 120, 90, say(0, 0, `zaps ${v.zaps}`, 26)));
    return things;
  },

  "05-secret-message": ({ v }) => {
    const tile = (letter, fill) => box(-24, -26, 48, 52, fill) + say(0, 9, letter, 28);
    const things = [], word = v.word || "", back = v.backwards;
    let now = -1;
    if ("letter" in v) {
      now = (back || "").length;
      if (word[now] !== v.letter) now -= 1;
    }
    [...word].forEach((c, i) => things.push(put(`word-${i}`, 200 + i * 60, i === now ? 58 : 72, tile(c, i === now ? "#ffc53d" : "#fff"))));
    if (word) things.push(put("word", 90, 80, say(0, 0, "word", 20)));
    if (back !== undefined) {
      things.push(put("back", 90, 185, say(0, 0, "backwards", 20)));
      [...back].forEach((c, i) => things.push(put(`back-${back.length - i}`, 200 + i * 60, 177, tile(c, "#f58fc0"))));
    }
    if ("loud" in v) things.push(put("loud", 540, 130, box(-85, -38, 170, 66, "#8b7cf0", 20) + say(0, 8, v.loud, 32, "#fff")));
    return things;
  },

  "06-shared-backpack": ({ v, refs }) => {
    const things = [], bags = new Map();
    for (const name of ["ana", "ben", "cat"]) {
      if (!Array.isArray(v[name])) continue;
      if (!bags.has(refs[name])) bags.set(refs[name], { items: v[name], owners: [] });
      bags.get(refs[name]).owners.push(name);
    }
    [...bags.values()].forEach(({ items, owners }, n) => {
      const x = bags.size === 1 ? 320 : 170 + n * 310;
      owners.forEach((name, i) => things.push(put(name, x + (owners.length === 1 ? -110 : i ? 115 : -115), 195,
        person({ ana: "#ff7f6b", ben: "#4f9df5", cat: "#8b7cf0" }[name], name))));
      things.push(put(`bag-${n}`, x, 195, shape("M-24,-104 q24,-34 48,0", "none") + box(-72, -106, 144, 106, "#7cc55b", 22)));
      items.forEach((it, i) => things.push(put(`bag-${n}-${i}-${it}`, x - 38 + (i % 3) * 38, 120 + Math.floor(i / 3) * 40, item(it))));
    });
    return things;
  },

  "07-boss-damage": ({ v, main }) => {
    const things = [];
    if ("health" in main) {
      const h = Math.max(0, main.health);
      things.push(put("boss", 480, 215, shape("M-66,0 Q-76,-120 0,-124 Q76,-120 66,0 Z", "#ff7f6b") + shape("M-40,-108 L-66,-146 L-16,-122 M40,-108 L66,-146 L16,-122", "#ffc53d") +
        eyes(0, -78, 22, 11) + shape("M-26,-34 L-13,-46 L0,-34 L13,-46 L26,-34", "none")));
      things.push(put("bar", 480, 44, box(-90, -20, 180, 26, "#fff") + `<rect x="-87" y="-17" width="${h * 3.48}" height="20" rx="6" fill="#7cc55b"/>` + say(0, 0, `health ${h}`, 18)));
    } else things.push(put("teach", 320, 60, say(0, 0, "Learning a new move", 22)));
    things.push(put("hero", 90, 215, person("#4f9df5"), 1.4));
    if ("power" in v) {
      things.push(put("sword", 210, 130, shape("M-6,30 V-26 L0,-38 L6,-26 V30 Z", "#e6eaf2") + box(-18, 28, 36, 8, "#c98f55", 3) + say(0, 66, `power ${v.power}`, 18)));
      things.push(put("shield", 335, 130, shape("M-28,-32 H28 V4 Q24,26 0,36 Q-24,26 -28,4 Z", "#8b7cf0") + say(0, 66, `armour ${v.armour}`, 18)));
    }
    if ("damage" in v) things.push(put(`damage-${v.damage}`, 272, 50, say(0, 0, `damage ${v.damage}`, 24, "#b3261e")));
    return things;
  },

  "08-loot-tally": ({ v }) => {
    const things = [put("chest", 120, 210, box(-74, -56, 148, 56, "#c98f55") + shape("M-74,-56 Q-74,-92 0,-92 Q74,-92 74,-56 Z", "#e0a866") + box(-10, -64, 20, 22, "#ffc53d", 4))];
    (v.chest || []).forEach((it, i) => things.push(put(`loot-${i}`, 60 + i * 32, 98, item(it))));
    if ("item" in v) things.push(put(`now-${v.item}`, 265, 110, ball(0, 0, 30, "#fff") + item(v.item) + say(0, 54, "item", 18)));
    if (v.tally) {
      things.push(put("shelf", 475, 190, box(-150, 0, 300, 12, "#c98f55", 4)));
      Object.entries(v.tally).forEach(([name, count], i) => things.push(put(`jar-${name}`, 380 + i * 95, 188,
        box(-36, -100, 72, 100, "#fff", 14) + `<g transform="translate(0,-68)">${item(name)}</g>` + say(0, -14, count, 30) + say(0, 34, name, 18))));
    }
    return things;
  },

  "09-bubble-sort": ({ v }) => {
    const bars = v.bars || [], things = [];
    const x = (i) => 320 + (i - (bars.length - 1) / 2) * 110;
    if ("i" in v && v.i + 1 < bars.length) {
      things.push(put("light", (x(v.i) + x(v.i + 1)) / 2, 212, `<rect x="-106" y="-196" width="212" height="202" rx="16" fill="#ffe9a8"/>`));
    }
    things.push(put("floor", 320, 208, box(-240, 0, 480, 8, "#8391ab", 4)));
    bars.forEach((n, i) => {
      const h = 40 + n * 18;
      things.push(put(`m-${n}`, x(i), 206, box(-34, -h, 68, h, colorOf(n), 26) + eyes(0, -h + 22, 12, 7) + say(0, -8, n, 22)));
    });
    return things;
  },

  "10-russian-dolls": ({ frames, returned }) => {
    const calls = frames.filter((f) => f.name === "weigh" && "dolls" in f.vars), things = [];
    calls.forEach((f, i) => {
      const last = i === calls.length - 1, n = f.vars.dolls;
      const note = last && returned !== undefined ? `answers ${returned}` : last ? "awake" : "waiting";
      things.push(put(`doll-${n}`, 85 + i * 118, 190,
        shape("M-40,0 Q-52,-62 -22,-84 Q-30,-132 0,-132 Q30,-132 22,-84 Q52,-62 40,0 Z", colorOf(n)) + ball(0, -104, 16, "#ffd9b8") +
        `<circle cx="-5" cy="-106" r="2.5"/><circle cx="5" cy="-106" r="2.5"/>` + say(0, -30, n, 30), 0.55 + n * 0.12));
      things.push(put(`note-${n}`, 85 + i * 118, 222, say(0, 0, note, 18, last && returned !== undefined ? "#14733f" : INK)));
    });
    if (!calls.length) {
      const total = frames[0]?.vars.total;
      things.push(put("rest", 320, 120, say(0, 0, total === undefined ? "No dolls open yet" : `All closed. The set weighs ${total}.`, 24)));
    }
    return things;
  },

  "11-plate-tower": ({ v }) => {
    const plates = v.plates || [];
    const plate = (name) => shape("M-78,-9 H78 Q66,11 34,11 H-34 Q-66,11 -78,-9 Z", PLATES[name] || "#cfd8e6") + say(0, 5, name, 15);
    const things = [put("table", 230, 212, box(-130, 0, 260, 12, "#c98f55", 4))];
    plates.forEach((name, i) => things.push(put(`plate-${name}`, 230, 199 - i * 24, plate(name))));
    if (v.top && !plates.includes(v.top)) {
      things.push(put(`plate-${v.top}`, 500, 130, plate(v.top)));
      things.push(put("taken", 500, 100, say(0, 0, "top, just taken", 18)));
    }
    if (v.next_up && plates.at(-1) === v.next_up) {
      things.push(put("look", 90, 204 - (plates.length - 1) * 24, say(0, 0, "next_up ▶", 18)));
    }
    if (!plates.length) things.push(put("empty", 230, 190, say(0, 0, "empty", 18)));
    return things;
  },

  "12-ice-cream-line": ({ v }) => {
    const line = v.line || [];
    const things = [put("cart", 85, 205, box(-60, -70, 120, 70, "#f58fc0") + shape("M-72,-122 H72 L60,-96 H-60 Z", "#fff") +
      shape("M-52,-96 V-70 M52,-96 V-70", "none") + shape("M-11,-32 L0,-6 L11,-32 Z", "#e0a866") + ball(0, -40, 13, "#fff"))];
    const guest = (name) => person(COLORS[(name.charCodeAt(0) + name.charCodeAt(1)) % COLORS.length], name);
    if (v.first && !line.includes(v.first)) {
      things.push(put(`p-${v.first}`, 200, 205, guest(v.first)));
      things.push(put("cone", 232, 160, shape("M-8,0 L0,22 L8,0 Z", "#e0a866") + ball(0, -6, 10, "#fff")));
    }
    line.forEach((name, i) => things.push(put(`p-${name}`, 320 + i * 82, 205, guest(name))));
    if (line.length) things.push(put("front", 320, 105, say(0, 0, "front ▼", 18)));
    if ("served" in v) things.push(put("served", 85, 48, say(0, 0, `served ${v.served}`, 22)));
    return things;
  },

  "13-treasure-hunt": ({ v }) => {
    const spots = { tree: [120, 175], rock: [320, 128], cave: [520, 175] };
    const pictures = {
      tree: box(-8, -20, 16, 34, "#c98f55", 3) + ball(0, -42, 30, "#7cc55b"),
      rock: shape("M-38,14 Q-40,-24 -8,-34 Q34,-36 38,14 Z", "#a9b4c6"),
      cave: shape("M-46,14 Q-48,-50 0,-52 Q48,-50 46,14 Z", "#8391ab") + shape("M-20,14 Q-20,-22 0,-24 Q20,-22 20,14 Z", INK),
    };
    const things = [], clues = ["tree", "rock", "cave"].map((n) => v[n]).filter(Boolean);
    for (const clue of clues) {
      const [x, y] = spots[clue.place];
      things.push(put(`spot-${clue.place}`, x, y, pictures[clue.place] + say(0, 38, clue.place, 18)));
    }
    for (const clue of clues.filter((c) => c.next)) {
      things.push(put(`path-${clue.place}-${clue.next.place}`, 0, 0, arrow(spots[clue.place], spots[clue.next.place], 52)));
    }
    if (v.here) {
      const [x, y] = spots[v.here.place];
      things.push(put("me", x, y - 48, person("#ff7f6b", ""), 0.65));
    } else if ("here" in v) things.push(put("over", 320, 222, say(0, 0, "here is None. The hunt is over!", 20)));
    if ("stops" in v) things.push(put("stops", 60, 36, say(0, 0, `stops ${v.stops}`, 22)));
    return things;
  },

  "14-guessing-tree": ({ v }) => {
    const things = [], spot = new Map();
    const walk = (branch, x, y, gap) => {
      if (!branch) return;
      spot.set(branch.number, [x, y]);
      for (const [side, d] of [["left", -1], ["right", 1]]) {
        if (!branch[side]) continue;
        things.push(put(`twig-${branch[side].number}`, 0, 0, shape(`M${x},${y} L${x + d * gap},${y + 72}`, "none")));
        walk(branch[side], x + d * gap, y + 72, gap / 2);
      }
    };
    walk(v.root, 320, 48, 130);
    for (const [n, [x, y]] of spot) {
      things.push(put(`leaf-${n}`, x, y, ball(0, 0, 25, v.here?.number === n ? "#ffc53d" : "#7cc55b") + say(0, 7, n, 20)));
    }
    if (v.here && spot.has(v.here.number)) {
      const [x, y] = spot.get(v.here.number);
      things.push(put("bird", x + 42, y - 14, shape("M-15,2 Q-13,-15 3,-14 Q16,-13 16,-2 Q14,12 -2,12 Q-15,12 -15,2 Z", "#4f9df5") +
        shape("M16,-5 L26,-1 L15,3", "#ffc53d") + shape("M-14,2 L-25,-5 L-22,8 Z", "#4f9df5") + `<circle cx="7" cy="-6" r="2.5"/>`));
    }
    if ("target" in v) things.push(put("target", 85, 60, box(-65, -28, 130, 42, "#fff") + say(0, 0, `find ${v.target}`, 20)));
    if ("looks" in v) things.push(put("looks", 570, 60, say(0, 0, `looks ${v.looks}`, 20)));
    return things;
  },

  "15-town-map": ({ v }) => {
    const spots = { home: [90, 105], park: [240, 50], shop: [240, 160], lake: [400, 105], cave: [555, 105] };
    const things = [], roads = v.roads || {}, known = new Set();
    for (const [from, places] of Object.entries(roads)) {
      known.add(from);
      for (const to of places) {
        known.add(to);
        const [a, b] = [from, to].sort();
        const [[x1, y1], [x2, y2]] = [spots[a], spots[b]];
        if (!things.some((t) => t.key === `road-${a}-${b}`)) {
          things.push(put(`road-${a}-${b}`, 0, 0, `<path d="M${x1},${y1} L${x2},${y2}" stroke="#8391ab" stroke-width="12" stroke-linecap="round"/>`));
        }
      }
    }
    for (const name of known) {
      const [x, y] = spots[name], away = v.steps?.[name];
      const fill = v.here === name ? "#ffc53d" : away !== undefined ? "#7cc55b" : "#fff";
      things.push(put(`place-${name}`, x, y, box(-38, -20, 76, 40, fill, 12) + say(0, 6, name, 18)));
      if (away !== undefined) things.push(put(`away-${name}`, x + 36, y - 24, ball(0, 0, 14, "#fff") + say(0, 6, away, 17)));
    }
    if (v.line) {
      things.push(put("line", 40, 232, say(0, 0, "line:", 18, INK, "start")));
      v.line.forEach((name, i) => things.push(put(`wait-${name}`, 130 + i * 90, 226, box(-38, -18, 76, 32, "#f58fc0", 10) + say(0, 4, name, 16))));
      if (!v.line.length) things.push(put("nobody", 90, 232, say(0, 0, "empty", 18, INK, "start")));
    }
    return things;
  },
};

function sampleHunt() {
  const cave = { place: "cave" }, rock = { place: "rock", next: cave }, tree = { place: "tree", next: rock };
  return { tree, rock, cave, here: tree };
}

function sampleTree() {
  const left = { number: 30, left: { number: 20 }, right: { number: 40 } };
  const root = { number: 50, left, right: { number: 70, left: { number: 60 } } };
  return { root, here: left, target: 40 };
}

// Example values, used for the pictures on the home screen.
const SAMPLES = {
  "01-potion-swap": { left: 3, right: 8 },
  "02-the-bouncer": { age: 15, vip: true, price: 40 },
  "03-coin-counter": { coin: 5, total: 12, big: 1 },
  "04-shrink-ray": { size: 40, zaps: 0 },
  "05-secret-message": { word: "stop", backwards: "ots", letter: "o" },
  "06-shared-backpack": { ana: ["rope", "map"] },
  "07-boss-damage": { health: 38, power: 12, armour: 4 },
  "08-loot-tally": { chest: ["gem", "coin", "gem"], tally: { gem: 2, coin: 1 } },
  "09-bubble-sort": { bars: [5, 2, 4, 1], i: 0 },
  "10-russian-dolls": { dolls: 4 },
  "11-plate-tower": { plates: ["red", "blue", "green"], top: "gold" },
  "12-ice-cream-line": { line: ["ben", "cat", "dan"], first: "ana", served: 1 },
  "13-treasure-hunt": sampleHunt(),
  "14-guessing-tree": sampleTree(),
  "15-town-map": { roads: { home: ["park", "shop"], lake: ["park", "shop", "cave"] }, steps: { home: 0, park: 1, shop: 1 }, here: "home" },
};

// ---------- from a snapshot to a picture ----------

// Turn a recorded value back into a normal JavaScript value.
// `made` remembers finished things, so shared and circular arrows work.
function plain(value, heap, made = new Map()) {
  if (value.ref) {
    if (made.has(value.ref)) return made.get(value.ref);
    const thing = heap[value.ref];
    if (thing.kind === "object") {
      const object = {};
      made.set(value.ref, object);
      for (const [key, x] of thing.items) object[key] = plain(x, heap, made);
      return object;
    }
    if (thing.kind === "dict") {
      return Object.fromEntries(thing.items.map(([k, x]) => [k.replace(/^'|'$/g, ""), plain(x, heap, made)]));
    }
    return thing.items.map(([, x]) => plain(x, heap, made));
  }
  if (value.type === "NoneType") return null;
  if (value.type === "str") return value.text.slice(1, -1);
  if (value.type === "bool") return value.text === "True";
  return Number(value.text);
}

function drawWorld(holder, id, state) {
  // NumPy levels use arrays.js, pandas levels use tables.js, and Linux levels use files.js.
  const things = holder.map ? holder.map(state, holder) : (WORLDS[id] || folderMap)(state);
  const before = holder.places || new Map();
  holder.places = new Map(things.map((t) => [t.key, t]));
  const spot = (t) => `translate(${t.x}px, ${t.y}px) scale(${t.scale})`;
  holder.innerHTML = `<svg viewBox="${holder.view || "0 0 640 250"}" role="img" aria-label="Picture of the level">${things.map((t) =>
    `<g style="transform:${spot(t)}">${t.art}</g>`).join("")}</svg>`;
  if (calm.matches || !holder.drawn) { holder.drawn = true; return; }
  [...holder.firstChild.children].forEach((node, i) => {
    const now = things[i], old = before.get(now.key) ?? before.get(now.from);
    if (!old) {
      node.animate([{ transform: `translate(${now.x}px, ${now.y - 24}px) scale(${now.scale * 0.6})`, opacity: 0 },
        { transform: spot(now), opacity: 1 }], { duration: 350, easing: "cubic-bezier(.3,1.6,.6,1)" });
    } else if (spot(old) !== spot(now)) {
      node.animate([{ transform: spot(old) }, { transform: spot(now) }], { duration: 450, easing: "ease-in-out" });
    }
  });
}

function worldFromStep(holder, id, step) {
  if (holder.images) return drawChart(holder, step);
  if (step.files || holder.map) return drawWorld(holder, id, step);
  const frames = step.frames.map((f) => ({ name: f.name,
    vars: Object.fromEntries(Object.entries(f.vars).map(([k, x]) => [k, plain(x, step.heap)])) }));
  const running = step.frames.at(-1);
  drawWorld(holder, id, {
    frames, main: frames[0].vars, v: frames.at(-1).vars,
    refs: Object.fromEntries(Object.entries(running.vars).map(([k, x]) => [k, x.ref])),
    returned: step.returned && frames.length > 1 ? plain(step.returned, step.heap) : undefined,
  });
}

// Call this once before drawing a recording.
function setUpPicture(holder, id, { steps, images, code }) {
  if (images?.length) setUpChart(holder, images);
  else if (MATHS[id]) {
    setUpMaths(holder, id, { steps, code });
    holder.classList.add("arrays");
  } else if (steps[0].files) holder.view = mapView(steps);
  else if (usesArrays(steps)) {
    holder.photo = id === "31-photo-filter";
    setUpArrays(holder, steps);
    holder.classList.add("arrays");
  } else if (usesTables(steps)) {
    setUpTables(holder, steps);
    holder.classList.add("arrays");
  }
}

function worldSample(holder, id) {
  if (ARRAY_SAMPLES[id]) return drawArraySample(holder, id);
  if (MATHS_SAMPLES[id]) return drawMathsSample(holder, id);
  if (CHART_SAMPLES[id]) return drawChartSample(holder, id);
  if (TABLE_SAMPLES[id]) return drawTableSample(holder, id);
  if (FOLDER_SAMPLES[id]) {
    holder.view = sampleView(FOLDER_SAMPLES[id]);
    return drawWorld(holder, id, FOLDER_SAMPLES[id]);
  }
  const v = SAMPLES[id];
  drawWorld(holder, id, { v, main: v, refs: {}, frames: id.startsWith("10")
    ? [4, 3, 2, 1].map((dolls) => ({ name: "weigh", vars: { dolls } })) : [{ name: "main", vars: v }] });
}

// ---------- the two characters ----------

// Byte, the robot who explains things.
function byteBody() {
  return `${shape("M0,-34 V-44", "none")}${ball(0, -42, 4, "#ff7f6b")}` +
    `${box(-30, -34, 60, 44, "#4f9df5", 14)}${box(-22, -26, 44, 26, "#e8f2ff", 8)}${eyes(0, -14, 10, 5)}${box(-18, 12, 36, 26, "#4f9df5", 8)}`;
}
const byteArt = () => `<svg viewBox="-40 -48 80 92" aria-hidden="true">${byteBody()}</svg>`;

// The bug you fight in Predict. It gets smaller as it loses health.
function bugArt(health, total) {
  const legs = [-22, 0, 22].map((y) => shape(`M-24,${y} L-48,${y - 8} M24,${y} L48,${y - 8}`, "none")).join("");
  const face = health ? eyes(0, -38, 9, 6) : say(0, -31, "x x", 18);
  return `<svg viewBox="-60 -70 120 120" role="img" aria-label="Bug with ${health} of ${total} health">` +
    `<g transform="scale(${0.6 + 0.4 * (health / total)})">${legs}${shape("M-10,-50 L-18,-66 M10,-50 L18,-66", "none")}` +
    `${ball(0, -36, 19, "#8b7cf0")}${shape("M0,-24 Q36,-22 32,14 Q26,42 0,42 Q-26,42 -32,14 Q-36,-22 0,-24 Z", "#ff7f6b")}` +
    `${shape("M0,-22 V40", "none")}${ball(-15, 2, 5, INK)}${ball(15, 2, 5, INK)}${ball(-12, 24, 4, INK)}${ball(12, 24, 4, INK)}${face}</g></svg>`;
}
