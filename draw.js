// THE DRAWER: turns one snapshot into a picture.
// It knows nothing about levels or scores. app.js calls drawStep().

// A small helper to make page elements: el("p", {class: "soft"}, "Hello")
function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value === true) node.setAttribute(key, "");
    else if (value !== false && value != null) node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c != null)); // text is added safely, never as HTML
  return node;
}

const calm = window.matchMedia("(prefers-reduced-motion: reduce)");

function sameValue(a, b) {
  return a && b && a.ref === b.ref && a.text === b.text && a.grad === b.grad;
}

// One coloured box. A value that lives elsewhere is drawn as a dot with an arrow.
function valueBox(value, changed) {
  const box = el("span", {
    class: `value ${value.ref ? "ref" : value.type}${changed ? " changed" : ""}`,
  }, value.ref ? "" : value.text);
  if (value.ref) box.dataset.to = value.ref;
  return box;
}

// If the item now at position i came from another position, which one?
function cameFrom(before, now, i) {
  if (!before || sameValue(before[i]?.[1], now[i][1])) return i;
  const j = before.findIndex((item, k) =>
    sameValue(item[1], now[i][1]) && !sameValue(item[1], now[k]?.[1]));
  return j === -1 ? i : j;
}

// Arrays and tables are drawn in the picture above, so here they are only a short label.
const inPicture = (thing) => thing?.kind === "array" || thing?.kind === "table";
// The maths pictures don't show every cell, so there the label holds the numbers.
function varBox(value, heap, changed, showCells) {
  const thing = heap[value.ref];
  const grad = value.grad ?? thing?.grad;
  if (grad) { // a PyTorch tensor that collects its slope
    const inside = value.grad ? value : { ...value, ref: undefined, type: "array", text: `[${thing.cells?.join(", ") ?? "..."}]` };
    return el("span", { class: "with-slope" }, valueBox(inside, changed), el("small", {}, `.grad ${grad}`));
  }
  if (!inPicture(thing)) return valueBox(value, changed);
  if (thing.kind === "table") {
    return el("span", { class: `value array${changed ? " changed" : ""}` },
      `${thing.shape.length === 1 ? "column" : "table"} ${shapeText(thing.shape)}`);
  }
  if (showCells && thing.cells) {
    const wide = thing.shape[1] ?? thing.cells.length, rows = [];
    for (let i = 0; i < thing.cells.length; i += wide) rows.push(`[${thing.cells.slice(i, i + wide).join(", ")}]`);
    return el("span", { class: `value array${changed ? " changed" : ""}` },
      thing.shape.length === 2 ? `[${rows.join(", ")}]` : rows[0] ?? "[]");
  }
  return el("span", { class: `value array${changed ? " changed" : ""}` },
    `array (${thing.shape.join(", ")}${thing.shape.length === 1 ? "," : ""}) ${thing.dtype}`);
}

function drawThing(id, thing, before, markers) {
  const box = el("div", { class: "thing" }, el("h3", {}, thing.type));
  box.dataset.key = `thing-${id}`;
  if (thing.kind === "list" || thing.kind === "set") {
    const numbers = thing.items.map(([, v]) => (v.type === "int" ? Number(v.text) : NaN));
    const biggest = Math.max(...numbers);
    const bars = numbers.length > 2 && biggest > 0 && numbers.every((n) => n >= 0);
    const cells = el("div", { class: "cells" });
    cells.dataset.id = id;
    thing.items.forEach(([label, value], i) => {
      const old = before?.items[i]?.[1];
      const shown = valueBox(value, before && !sameValue(old, value));
      if (bars) shown.style.height = `${36 + (numbers[i] / biggest) * 90}px`;
      shown.dataset.key = `cell-${id}-${i}`;
      shown.dataset.from = `cell-${id}-${before ? cameFrom(before.items, thing.items, i) : i}`;
      const cell = el("div", { class: "cell" }, shown);
      if (thing.kind === "list") {
        cell.append(el("small", {}, label));
        if (markers.length) {
          const here = markers.filter((m) => m.at === i).map((m) => m.name);
          cell.append(el("small", { class: "pointer" }, here.length ? `▲ ${here.join(" ")}` : ""));
        }
      }
      cells.append(cell);
    });
    if (!thing.items.length) cells.append(el("span", { class: "soft" }, "empty"));
    box.append(cells);
  } else {
    const pairs = el("div", { class: "pairs" });
    pairs.dataset.id = id;
    for (const [label, value] of thing.items) {
      const old = before?.items.find(([l]) => l === label)?.[1];
      pairs.append(el("div", { class: "var" }, el("span", {}, label),
        valueBox(value, before && !sameValue(old, value))));
    }
    if (!thing.items.length) pairs.append(el("span", { class: "soft" }, "empty"));
    box.append(pairs);
  }
  if (thing.size > thing.items.length) {
    box.append(el("small", { class: "soft" }, `and ${thing.size - thing.items.length} more`));
  }
  return box;
}

function drawArrows(scene) {
  scene.querySelector("svg")?.remove();
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("width", "1");
  svg.setAttribute("height", "1");
  const home = scene.getBoundingClientRect();
  const x0 = home.left - scene.scrollLeft + scene.clientLeft;
  const y0 = home.top - scene.scrollTop + scene.clientTop;
  for (const dot of scene.querySelectorAll("[data-to]")) {
    const target = scene.querySelector(`[data-id="${dot.dataset.to}"]`);
    if (!target) continue;
    const a = dot.getBoundingClientRect(), b = target.getBoundingClientRect();
    const x1 = a.left + a.width / 2 - x0, y1 = a.top + a.height / 2 - y0;
    const x2 = b.left - 6 - x0, y2 = b.top + Math.min(b.height / 2, 24) - y0;
    const bend = Math.max(24, Math.abs(x2 - x1) / 2);
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", `M${x1},${y1} C${x1 + bend},${y1} ${x2 - bend},${y2} ${x2},${y2}` +
      ` M${x2 - 8},${y2 - 6} L${x2},${y2} L${x2 - 8},${y2 + 6}`);
    svg.append(path);
  }
  scene.append(svg);
}

// Draw `step`. `before` is the snapshot shown just before it (or null).
function drawStep(scene, step, before, pointers, showCells = false) {
  // 1. Note where every box is now.
  const places = new Map();
  for (const box of scene.querySelectorAll("[data-key]")) {
    places.set(box.dataset.key, box.getBoundingClientRect());
  }

  // 2. Build the new picture.
  const left = el("div"), right = el("div");
  const running = step.frames.at(-1);
  for (const frame of step.frames) {
    const old = before?.frames.find((f) => f.id === frame.id);
    const box = el("div", { class: `frame${frame === running ? " active" : ""}` },
      el("h3", {}, frame.name));
    box.dataset.key = `frame-${frame.id}`;
    for (const [name, value] of Object.entries(frame.vars)) {
      box.append(el("div", { class: "var" }, el("span", {}, name),
        varBox(value, step.heap, before && !sameValue(old?.vars[name], value), showCells)));
    }
    left.append(box);
  }
  for (const [id, thing] of Object.entries(step.heap)) {
    if (inPicture(thing)) continue;
    // Find position variables, such as i in bars[i], to mark on this list.
    const markers = [];
    for (const [name, value] of Object.entries(running.vars)) {
      if (String(value.ref) !== id) continue;
      for (const index of pointers[name] || []) {
        const at = running.vars[index];
        if (at?.type === "int") markers.push({ name: index, at: Number(at.text) });
      }
    }
    right.append(drawThing(id, thing, before?.heap[id], markers));
  }
  scene.classList.toggle("only-frames", !right.children.length && Object.values(step.heap).some(inPicture));
  scene.replaceChildren(left, right);
  drawArrows(scene);

  // 3. Slide each box from its old place to its new one.
  if (calm.matches || !before) return;
  for (const box of scene.querySelectorAll("[data-key]")) {
    const old = places.get(box.dataset.from || box.dataset.key);
    if (!old) {
      box.animate([{ opacity: 0, transform: "scale(.8)" }, { opacity: 1, transform: "none" }], 250);
      continue;
    }
    if (!box.dataset.from) continue;
    const now = box.getBoundingClientRect();
    const dx = old.left - now.left, dy = old.bottom - now.bottom;
    if (Math.abs(dx) > 1) {
      box.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }],
        { duration: 350, easing: "ease-in-out" });
    }
  }
}
