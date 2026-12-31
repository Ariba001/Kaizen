// THE FOLDER MAP: draws a Linux snapshot (folders, files and where you are).
// Linux levels all share this one picture, because it is drawn from the real
// files. world.js animates it, so a moved file really travels across the map.

const COLUMN = 158;

function icon(file, here) {
  if (file.kind === "folder") {
    return shape("M-15,-10 h11 l4,5 h15 v17 h-30 z", here ? "#ffc53d" : "#f3e0b5");
  }
  return shape("M-10,-13 h13 l7,7 v19 h-20 z", file.mode.includes("x") ? "#7cc55b" : "#fff");
}

// Give each thing a column (how deep it is) and a row (its first child sits
// right beside it, and every other child goes lower).
function layout(files) {
  const parentOf = (path) => (path.includes("/") ? path.slice(0, path.lastIndexOf("/")) : "");
  const childrenOf = (path) => files.filter((f) => parentOf(f.path) === path);
  const spots = new Map();
  let rows = 0, columns = 0;
  (function place(file, column) {
    const inside = childrenOf(file.path);
    columns = Math.max(columns, column + 1);
    spots.set(file.path, { column, row: rows });
    inside.forEach((child, i) => { if (i) rows += 1; place(child, column + 1); });
  })({ path: "" }, 0);
  return { spots, parentOf, rows: rows + 1, columns };
}

// How much of the picture to show. Few files need only a low, wide strip.
function mapView(steps) {
  const rows = Math.max(...steps.map((step) => layout(step.files).rows));
  return `0 0 640 ${Math.min(250, Math.max(2, rows) * 44 + 16)}`;
}

function sampleView({ files }) {
  const { rows, columns } = layout(files);
  const wide = Math.min(640, columns * COLUMN + 10), high = wide * 250 / 640;
  return `0 ${(rows * 44 + 16 - high) / 2} ${wide} ${high}`;
}

function folderMap({ files, folder }) {
  const all = [{ path: "", id: "home", kind: "folder", mode: "" }, ...files];
  const { spots, parentOf, rows } = layout(files);
  const high = Math.min(44, 236 / rows), size = Math.min(1, high / 32);
  const at = (path) => {
    const { column, row } = spots.get(path);
    return [column * COLUMN + 48, 8 + high * (row + 0.5)];
  };
  const here = folder === "~" ? "" : folder.startsWith("~/") ? folder.slice(2) : null;

  const lines = files.map((file) => {
    const [x1, y1] = at(parentOf(file.path)), [x2, y2] = at(file.path);
    return `M${x1},${y1 + 12 * size} ${y1 === y2 ? `M${x2 - 48},${y2}` : `V${y2}`} H${x2 - 20}`;
  }).join(" ");
  const things = [put("lines", 0, 0, `<path d="${lines}" fill="none" stroke="#8391ab" stroke-width="2"/>`)];
  for (const file of all) {
    const name = file.path ? file.path.split("/").at(-1) : "~ (home)";
    const short = name.length > 14 ? `${name.slice(0, 13)}…` : name;
    things.push(put(`file-${file.id}`, ...at(file.path),
      icon(file, file.path === here) + say(20, 6, short, 16, INK, "start"), size));
  }
  // Byte stands beside the folder you are in, or in the corner if you left home.
  const known = here !== null && spots.has(here);
  const [x, y] = known ? at(here) : [560, 40];
  things.push(put("byte", known ? x - 31 : x, y, byteBody(), 0.36 * size));
  if (!known) things.push(put("away", 560, 75, say(0, 0, folder, 16)));
  return things;
}

// Under the map: what each file says. `rules` also shows the permissions.
function drawFiles(scene, step, before, rules) {
  scene.classList.add("files");
  const cards = step.files.filter((f) => rules || f.kind === "file").map((file) => {
    const old = before?.files.find((f) => f.id === file.id);
    const changed = before && (!old || ["path", "text", "mode"].some((k) => old[k] !== file[k]));
    const inside = file.kind === "folder" ? null
      : el("pre", {}, file.text == null ? "You aren't allowed to read this." : file.text || "(empty)");
    return el("div", { class: `file${changed ? " changed" : ""}` },
      el("h3", {}, file.path + (file.kind === "folder" ? "/" : "")),
      rules ? el("p", { class: "soft" }, file.mode) : null, inside);
  });
  scene.replaceChildren(...(cards.length ? cards : [el("p", { class: "soft" }, "There are no files yet.")]));
}

// Small pictures for the level list.
const sampleFiles = (...paths) => paths.map((path, i) => ({
  path: path.replace(/\/$/, ""), id: i, kind: path.endsWith("/") ? "folder" : "file", mode: path.endsWith(".sh") ? "x" : "" }));
const FOLDER_SAMPLES = {
  "16-lost-robot": { folder: "~/kitchen", files: sampleFiles("garden/", "garden/tree.txt", "kitchen/", "kitchen/cake.txt") },
  "17-secret-base": { folder: "~", files: sampleFiles("base/", "base/door.txt", "base/tunnel/", "base/tunnel/exit/") },
  "18-moving-day": { folder: "~", files: sampleFiles("attic/", "attic/box.txt", "van/", "van/box.txt", "van/lamp.txt") },
  "19-sticker-sort": { folder: "~", files: sampleFiles("pics/", "pics/moon.png", "pics/sun.png", "texts/", "texts/star.txt") },
  "20-long-scroll": { folder: "~", files: sampleFiles("heroes.txt", "top.txt") },
  "21-clue-hunter": { folder: "~", files: sampleFiles("clues.txt", "suspects/", "suspects/ana.txt", "suspects/ben.txt") },
  "22-pizza-vote": { folder: "~", files: sampleFiles("menu.txt", "votes.txt") },
  "23-locked-chest": { folder: "~", files: sampleFiles("open.sh", "treasure.txt") },
};
