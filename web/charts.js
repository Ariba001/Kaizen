// THE CHART VIEW: shows the real chart that Matplotlib drew.
// The recorder saved a picture each time the chart changed. A blue frame marks
// what the last line added.

// An <img> can't run scripts, so it is a safe way to show a picture made by code.
const chartImage = ({ svg }, alt) =>
  el("img", { class: "chart", alt, src: `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}` });

function setUpChart(holder, images) {
  holder.images = images;
  holder.classList.add("charts");
  holder.style.aspectRatio = images.at(-1).ratio; // so the page doesn't jump
}

function chartWords(facts) {
  const drawn = facts.panels.map((p) => [p.title, p.lines.length && `${p.lines.length} lines`,
    p.groups.length && `${p.groups[0].bars.length} bars`, p.dots.length && `${p.dots.length} dots`]
    .filter(Boolean).join(", ") || "empty chart");
  return `Chart: ${drawn.join("; ")}`;
}

function drawChart(holder, step) {
  if (!step.chart) {
    holder.replaceChildren(el("p", { class: "soft empty" }, "No chart yet"));
    return;
  }
  const { image, facts, fresh } = step.chart;
  holder.replaceChildren(chartImage(holder.images[image], chartWords(facts)),
    ...fresh.map(([x, y, wide, high]) => {
      const box = el("div", { class: "fresh" });
      // A little room around it, but never outside the picture
      const left = Math.max(0, x - 0.01), top = Math.max(0, y - 0.015);
      box.style.cssText = `left:${left * 100}%;top:${top * 100}%;` +
        `width:${Math.min(1 - left, wide + 0.02) * 100}%;height:${Math.min(1 - top, high + 0.03) * 100}%`;
      return box;
    }));
}

// Small pictures for the level list.
const chartAxes = (x, y, w, h) => `<path d="M${x},${y} v${h} h${w}" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`;
const chartLine = (points, color, more = "") =>
  `<polyline points="${points}" fill="none" stroke="${color}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round" ${more}/>`;
const chartBars = (x, floor, wide, heights, color, gap = 14) =>
  heights.map((h, i) => box(x + i * (wide + gap), floor - h, wide, h, color, 3)).join("");
const CHART_SAMPLES = {
  "40-coffee-chart": chartAxes(170, 40, 300, 170) + chartLine("200,160 260,130 320,180 380,70 440,100", "#4f9df5"),
  "41-running-race": chartAxes(170, 40, 300, 170) + chartLine("200,180 280,140 360,120 440,60", "#ff7f6b") +
    chartLine("200,150 280,120 360,105 440,95", "#4f9df5", 'stroke-dasharray="4 14"'),
  "42-chart-picker": chartAxes(60, 60, 150, 140) + chartBars(76, 198, 30, [80, 40, 110], "#ffc53d") +
    chartAxes(250, 60, 150, 140) + [[275, 170], [305, 140], [340, 120], [375, 85]].map(([x, y]) => ball(x, y, 9, "#2fb6a8")).join("") +
    chartAxes(440, 60, 150, 140) + chartBars(450, 198, 40, [60, 105, 30], "#8b7cf0", 0),
  "43-honest-chart": chartAxes(120, 50, 170, 150) + chartBars(140, 198, 34, [60, 130, 20], "#ff7f6b") +
    chartAxes(350, 50, 170, 150) + chartBars(370, 198, 34, [122, 130, 117], "#7cc55b"),
  "44-cafe-story": chartAxes(200, 25, 100, 80) + chartLine("210,45 245,65 285,90", "#4f9df5") +
    chartAxes(340, 25, 100, 80) + chartBars(350, 103, 20, [25, 45, 65], "#ffc53d", 8) +
    chartAxes(200, 140, 100, 80) + [[220, 200], [245, 180], [275, 160]].map(([x, y]) => ball(x, y, 7, "#2fb6a8")).join("") +
    chartAxes(340, 140, 100, 80) + chartBars(347, 218, 28, [30, 60, 20], "#8b7cf0", 0),
};
function drawChartSample(holder, id) {
  holder.innerHTML = `<svg viewBox="0 0 640 250" role="img" aria-label="Picture of the level">${CHART_SAMPLES[id]}</svg>`;
}
