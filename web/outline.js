// THE OUTLINE: the list on the left. Sections hold chapters, chapters
// hold levels, and levels hold the ideas they teach. app.js calls showOutline() and markOutline().

const outline = document.getElementById("outline");

function showOutline(levels) {
  if (!outline.children.length) buildOutline(levels);
  for (const level of levels) { // tick the levels where every stage is done
    outline.querySelector(`[data-level="${level.id}"] .tick`).textContent =
      level.done.length === Object.keys(STAGE_NAMES).length ? " ✓" : "";
  }
}

function buildOutline(levels) {
  const sections = [...new Set(levels.map((level) => level.section))];
  const chaptersIn = (section) => [...new Set(levels.filter((l) => l.section === section).map((l) => l.chapter))];
  const levelList = (chapter) => levels.map((level, i) => level.chapter !== chapter ? null :
    el("li", {}, el("details", { "data-level": level.id },
      el("summary", {}, `${i + 1}. ${level.title}`, el("span", { class: "tick" })),
      el("ul", {}, ...level.ideas.map((idea, n) =>
        el("li", {}, el("a", { href: `#/level/${level.id}/learn/${n + 1}` }, idea)))))));
  outline.append(el("details", { class: "all", open: window.innerWidth > 1000 },
    el("summary", {}, "What you'll learn"),
    ...sections.map((section, n) => el("details", { class: "section", open: true },
      el("summary", {}, `${n + 1}. ${section}`),
      ...chaptersIn(section).map((chapter) => el("details", { class: "part-of" },
        el("summary", {}, chapter), el("ul", {}, ...levelList(chapter))))))));
}

// Open the level being played, and highlight the idea being taught (if any).
function markOutline(id, idea) {
  for (const level of outline.querySelectorAll("[data-level]")) {
    const here = level.dataset.level === id;
    if (here !== level.classList.contains("here")) level.open = here;
    level.classList.toggle("here", here);
    level.querySelectorAll("a").forEach((link, n) => {
      if (here && n + 1 === idea) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
    if (here) {
      level.closest(".part-of").open = true;
      level.closest(".section").open = true;
      // Scroll only the list, never the page.
      const row = level.getBoundingClientRect(), list = outline.getBoundingClientRect();
      if (row.top < list.top || row.bottom > list.bottom) outline.scrollTop += row.top - list.top - 60;
    }
  }
}
