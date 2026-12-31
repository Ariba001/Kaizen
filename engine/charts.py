"""THE CHART WATCHER: helps the recorder understand Matplotlib charts.

It runs inside the locked box. After each line it does two things:
  - it saves the real chart as a picture                 (Camera.look)
  - it reads plain facts from it: lines, bars, titles... (facts_of)
The browser shows the picture. chart_questions.py uses the facts.
"""
import glob
import io
import math
import os
import shutil
import sys
import tempfile
import time

try:
    import arrays               # inside the box
except ImportError:
    from engine import arrays   # in the server, which only uses told()

SIZE = (6.4, 3.3)          # inches: wide and low, to fit beside the code
MAX_DRAWING = 2.5          # seconds of drawing per run. After that, only the last chart


def get_ready(libs):
    """Load Matplotlib so that it draws to a file, not to a window."""
    # Searching for fonts takes a second, so setup_libs.sh saved the list.
    folder = tempfile.mkdtemp(prefix="charts-")
    for saved in glob.glob(os.path.join(libs, "kaizen_fonts", "fontlist*.json")):
        shutil.copy(saved, folder)
    os.environ["MPLCONFIGDIR"] = folder
    import matplotlib
    matplotlib.use("agg")
    import matplotlib.pyplot
    set_look()
    shutil.rmtree(folder, ignore_errors=True)


def set_look():
    import matplotlib
    matplotlib.rcParams.update({"figure.figsize": SIZE, "figure.constrained_layout.use": True,
                                "font.size": 11, "patch.force_edgecolor": True, "patch.edgecolor": "white", "svg.hashsalt": "kaizen"})


def pyplot():
    """Matplotlib, but only once it is completely loaded."""
    plt = sys.modules.get("matplotlib.pyplot")
    return plt if hasattr(plt, "get_fignums") else None


def name_of(obj):
    """What to call a chart object in the list of variables, or None."""
    if arrays.is_array(obj) and obj.dtype == object and obj.size and name_of(obj.flat[0]):
        return " × ".join(map(str, obj.shape)) + " drawing areas"
    if not type(obj).__module__.startswith("matplotlib"):
        return None
    kind = type(obj).__name__
    return {"Figure": "a figure", "Axes": "a drawing area", "BarContainer": "a set of bars",
            "Line2D": "a line", "PathCollection": "the dots"}.get(kind, f"a chart part ({kind})")


# ---------- reading a chart ----------

def plain(value):
    """A value as short text. 10.0 becomes 10, as on the chart itself."""
    if isinstance(value, str):
        return value
    text = arrays.text(value)
    return text.removesuffix(".0")


def place_of(ax):
    """Where a chart sits, such as 'top left'."""
    spot = ax.get_subplotspec()
    if spot is None:
        return ""
    rows, columns = spot.get_gridspec().get_geometry()
    row, column = spot.rowspan.start, spot.colspan.start
    if rows > 2 or columns > 2:
        return f"row {row}, column {column}"
    words = [["top", "bottom"][row]] if rows == 2 else []
    return " ".join(words + ([["left", "right"][column]] if columns == 2 else []))


def bars_of(ax, container):
    sideways = container.orientation == "horizontal"
    axis = ax.yaxis if sideways else ax.xaxis
    names = {i: name for name, i in getattr(axis.get_units(), "_mapping", {}).items()}
    found = []
    for bar in container.patches:
        start, wide = (bar.get_y(), bar.get_height()) if sideways else (bar.get_x(), bar.get_width())
        middle = round(start + wide / 2, 6)
        found.append({"name": plain(names.get(middle, middle)), "from": start, "to": start + wide,
                      "height": plain(bar.get_width() if sideways else bar.get_height())})
    # In a histogram every bar starts where the last one stopped.
    touching = len(found) > 1 and all(abs(a["to"] - b["from"]) < 1e-9 for a, b in zip(found, found[1:]))
    for bar in found:
        bar["from"], bar["to"] = plain(round(bar["from"], 4)), plain(round(bar["to"], 4))
    return {"histogram": touching, "bars": found}


def facts_of(figure):
    panels = []
    for ax in figure.axes:
        lines, flat = [], 0
        for line in ax.lines:
            if line.get_transform() != ax.transData:
                flat += 1                      # axhline and axvline
                continue
            x, y = line.get_xdata(orig=True), line.get_ydata(orig=True)
            lines.append({"x": [plain(v) for v in x], "y": [plain(v) for v in y]})
        legend = ax.get_legend()
        panels.append({
            "place": place_of(ax), "title": ax.get_title(), "xlabel": ax.get_xlabel(), "ylabel": ax.get_ylabel(),
            "lines": lines, "flat": flat,
            "groups": [bars_of(ax, c) for c in ax.containers if hasattr(c, "orientation")],
            "dots": [[plain(v) for v in dot] for c in ax.collections for dot in c.get_offsets().tolist()],
            "legend": None if legend is None else [t.get_text() for t in legend.get_texts()],
            "words": [t.get_text() for t in ax.texts],
            "start": plain(round(float(ax.get_ylim()[0]), 4)),
        })
    return {"title": figure.get_suptitle(), "panels": panels}


def pieces(figure):
    """Everything on the chart that could be new: [(key, artist), ...]"""
    found = [("title", figure.get_suptitle(), figure._suptitle)] if figure.get_suptitle() else []
    for n, ax in enumerate(figure.axes):
        parts = [*ax.lines, *ax.patches, *ax.collections, *ax.texts, ax.get_legend()]
        found += [(n, id(part), part) for part in parts if part is not None]
        found += [(n, word.get_text(), word) for word in (ax.title, ax.xaxis.label, ax.yaxis.label) if word.get_text()]
    return found


def edges_of(part):
    """Left, bottom, right and top of one piece, in dots on the page."""
    if hasattr(part, "get_offsets"):            # scatter dots only know their centres
        spots = part.get_offset_transform().transform(part.get_offsets())
        edges = [*(spots.min(axis=0) - 6), *(spots.max(axis=0) + 6)] if len(spots) else []
    else:
        box = part.get_window_extent()
        edges = [box.x0, box.y0, box.x1, box.y1]
    return edges if edges and all(math.isfinite(e) for e in edges) else None


class Camera:
    """Takes a picture of the newest chart whenever it has changed."""

    def __init__(self):
        self.images, self.seen, self.spent = [], {}, 0
        self.last = None

    def look(self, final=False):
        plt = pyplot()
        if plt is None or not plt.get_fignums():
            return None
        figure = plt.figure(plt.get_fignums()[-1]) if len(plt.get_fignums()) > 1 else plt.gcf()
        if self.last and self.last["id"] == id(figure) and not figure.stale:
            return {**self.last["view"], "fresh": []}
        if self.spent > MAX_DRAWING and not final:
            return self.last and {**self.last["view"], "fresh": []}
        began = time.monotonic()
        try:
            picture = draw(figure)
            view = {"image": len(self.images), "facts": facts_of(figure), "fresh": self.fresh(figure)}
        except Exception:
            return self.last and {**self.last["view"], "fresh": []}    # half-built charts can't be drawn
        self.images.append(picture)
        figure.stale = False                    # Matplotlib sets this again after a change
        self.last = {"id": id(figure), "view": view}
        self.spent += time.monotonic() - began
        return view

    def fresh(self, figure):
        """Boxes around the new pieces, as parts of the width and height (0 to 1)."""
        before = self.seen.get(id(figure), set())
        now = pieces(figure)
        self.seen[id(figure)] = {(n, key) for n, key, _ in now}
        boxes, (wide, high) = {}, figure.bbox.size
        for n, key, part in now:
            if (n, key) in before:
                continue
            edges = edges_of(part)
            if edges is None:
                continue
            old = boxes.get(n)
            boxes[n] = edges if old is None else [*map(min, old[:2], edges[:2]), *map(max, old[2:], edges[2:])]
        return [[round(float(v), 4) for v in (x0 / wide, 1 - y1 / high, (x1 - x0) / wide, (y1 - y0) / high)]
                for x0, y0, x1, y1 in boxes.values()]


def draw(figure):
    """The chart as SVG, the same kind of picture the rest of the game uses."""
    page = io.StringIO()
    figure.savefig(page, format="svg", metadata={"Date": None})
    figure.draw_without_rendering()             # puts every piece in its final place
    wide, high = figure.get_size_inches()
    text = page.getvalue()
    return {"svg": text[text.index("<svg"):], "ratio": round(float(wide / high), 3)}


# ---------- checking answers ----------

def picture_from(result):
    """The figure a player's function made, however they returned it."""
    figure = result if hasattr(result, "savefig") else getattr(result, "figure", None)
    plt = pyplot()
    return figure or (plt.gcf() if plt and plt.get_fignums() else None)


def parts_of(panel):
    """A chart's facts in the short form that level tests use."""
    groups = panel["groups"]
    return {
        "title": panel["title"], "xlabel": panel["xlabel"], "ylabel": panel["ylabel"],
        "lines": [[line["x"], line["y"]] for line in panel["lines"]],
        "bars": [[b["name"], b["height"]] for g in groups if not g["histogram"] for b in g["bars"]],
        "counts": [b["height"] for g in groups if g["histogram"] for b in g["bars"]],
        "dots": panel["dots"], "legend": panel["legend"] or [], "start": panel["start"],
    }


def tidy(value):
    """3, 3.0 and '3' all count as the same number."""
    if isinstance(value, list):
        return [tidy(v) for v in value]
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return value


NAMES = {"title": "title", "xlabel": "words under the chart", "ylabel": "words beside the chart",
         "lines": "lines", "bars": "bars", "counts": "histogram bars", "dots": "dots",
         "legend": "legend", "start": "start of the upright axis"}


def in_words(part, value):
    if not value and part != "start":
        return f"{NAMES[part]}: none"
    if part == "lines":
        value = "; ".join(f"x {', '.join(map(plain, x))} and y {', '.join(map(plain, y))}" for x, y in value)
    elif part == "bars":
        value = ", ".join(f"{plain(n)} {plain(h)}" for n, h in value)
    elif part == "dots":
        value = ", ".join(f"({plain(x)}, {plain(y)})" for x, y in value)
    elif isinstance(value, list):
        value = ", ".join(map(plain, value))
    return f"{NAMES[part]}: {value}"


def compare(result, want):
    """`want` is a list with one entry per chart, such as [{"title": "Tea"}].
    Only the parts it names are checked, so colours and extras are free."""
    figure = picture_from(result)
    if figure is None or not figure.axes:
        return {"ok": False, "expected": told(want), "got": "no chart",
                "chart_hint": "There is no chart yet. Start with fig, ax = plt.subplots()."}
    panels = [parts_of(p) for p in facts_of(figure)["panels"]]
    row = {"expected": told(want), "image": draw(figure)}
    if len(panels) != len(want):
        return {**row, "ok": False, "got": f"{len(panels)} chart{'s' * (len(panels) != 1)}",
                "chart_hint": f"The figure should hold {len(want)} chart{'s' * (len(want) != 1)}."}
    wrong = [part for mine, wanted in zip(panels, want) for part in wanted
             if tidy(mine[part]) != tidy(wanted[part])]
    row["got"] = told([{part: mine[part] for part in wanted} for mine, wanted in zip(panels, want)])
    if wrong:
        row["chart_hint"] = f"Look at the {NAMES[wrong[0]]} first, and compare with what was expected."
    return {**row, "ok": not wrong}


def told(want):
    many = len(want) > 1
    return "\n".join((f"chart {i}, " if many else "") + in_words(part, value)
                     for i, panel in enumerate(want, 1) for part, value in panel.items())
