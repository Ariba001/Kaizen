"""THE CHART QUESTIONS: asks what the next line will do to a chart.

The answers come from the facts that charts.py read from the real chart after
the line had run.
"""
PLACES = {"title": "Above the chart", "xlabel": "Under the chart", "ylabel": "Beside the upright axis"}


def panels(step):
    return step["chart"]["facts"]["panels"] if step.get("chart") else []


def number(text):
    try:
        return float(text)
    except ValueError:
        return None


def joined(words):
    return ", ".join(words)


def changes(step, after):
    """Pairs of (chart before, chart after). A brand new figure has no 'before'."""
    old, new = panels(step), panels(after)
    empty = {"title": "", "xlabel": "", "ylabel": "", "lines": [], "flat": 0, "groups": [],
             "dots": [], "legend": None, "words": [], "start": None}
    fits = len(old) == len(new) and all(
        len(a[key]) <= len(b[key]) for a, b in zip(old, new) for key in ("lines", "groups", "dots"))
    return [(a, b) for a, b in zip(old if fits else [empty] * len(new), new)]


def added(old, new):
    """What appeared on one chart, in words, with its kind and its size."""
    found = []
    for line in new["lines"][len(old["lines"]):]:
        found.append(("line", len(line["x"])))
    for group in new["groups"][len(old["groups"]):]:
        found.append(("histogram" if group["histogram"] else "bars", len(group["bars"])))
    if len(new["dots"]) > len(old["dots"]):
        found.append(("dots", len(new["dots"]) - len(old["dots"])))
    return found


def in_words(kind, count):
    s = "s" * (count != 1)
    return {"line": f"a line through {count} point{s}", "bars": f"{count} bar{s}, one for each name",
            "histogram": f"{count} bar{s} that count how many values fall in each range",
            "dots": f"{count} separate dot{s}"}[kind]


def news(step, after):
    """One plain sentence for the story, or ''."""
    if after.get("chart") and len(panels(after)) != len(panels(step)):
        count = len(panels(after))
        return "There is an empty chart now." if count == 1 else f"There are {count} empty charts now."
    if step.get("chart") and after.get("chart") and not sum(added(a, b) != [] for a, b in changes(step, after)) \
            and any(p["lines"] or p["groups"] or p["dots"] for p in panels(step)) \
            and not any(p["lines"] or p["groups"] or p["dots"] for p in panels(after)):
        return "A new, empty chart was started."
    told = []
    for old, new in changes(step, after):
        where = f"The {new['place']} chart" if new["place"] else "The chart"
        told += [f"{where} got {in_words(*thing)}." for thing in added(old, new)]
        told += [f"{where} got the words '{new[key]}'." for key in PLACES if new[key] and new[key] != old[key]]
        if new["flat"] > old["flat"]:
            told.append(f"{where} got a straight line right across.")
        if step.get("chart") and new["start"] != old["start"] and not added(old, new) and old["start"]:
            told.append(f"The upright axis now starts at {new['start']}.")
        if new["legend"] is not None and old["legend"] is None:
            told.append(f"{where} got a legend.")
        if len(new["words"]) > len(old["words"]):
            told.append(f"{where} got numbers on it: {joined(new['words'][len(old['words']):])}.")
    if after.get("chart") and step.get("chart"):
        title = after["chart"]["facts"]["title"]
        if title and title != step["chart"]["facts"]["title"]:
            told.append(f"The whole figure got the title '{title}'.")
    return " ".join(told)


def questions(step, after, code):
    """[(prompt, answer, [(wrong answer, mistake)], difficulty)] for one line."""
    found = []
    if not after.get("chart"):
        return found
    count = len(panels(after))
    if count > 1 and count != len(panels(step)):
        found.append(("How many charts will this figure hold?", str(count),
                      [(str(n), "wrong-math") for n in (count // 2 + 2, 1, 2, count + 1) if n != count], 15))
        return found
    for old, new in changes(step, after):
        where = f" on the {new['place']} chart" if new["place"] else ""
        for kind, size in added(old, new):
            others = [(in_words(k, size), "wrong-chart") for k in ("dots", "line", "bars", "histogram") if k != kind]
            found.append(("What will this code draw?", in_words(kind, size), others, 14))
            if new["place"]:
                spots = [(p["place"][0].upper() + p["place"][1:], "wrong-panel") for p in panels(after) if p is not new]
                found.append(("Where in the figure will it be drawn?",
                              new["place"][0].upper() + new["place"][1:], spots, 24))
            if kind == "line":
                line = new["lines"][-1]
                at = max(1, len(line["x"]) // 2) if size > 1 else 0
                wrong = [(y, "wrong-point") for y in (line["y"][at - 1], *line["y"][at + 1:], *line["y"])]
                found.append((f"How high will the new line be at {line['x'][at]}{where}?", line["y"][at],
                              wrong + [(line["x"][at], "wrong-way-round")], 20))
            if kind == "dots":
                x, y = new["dots"][-1]
                wrong = [(x, "wrong-way-round")] + [(dot[1], "wrong-point") for dot in new["dots"]]
                found.append((f"How high will the last dot be{where}?", y, wrong, 22))
            if kind == "bars":
                bars = new["groups"][-1]["bars"]
                best = max(bars, key=lambda b: number(b["height"]))
                if sum(b["height"] == best["height"] for b in bars) == 1:
                    found.append((f"Which bar will be the tallest{where}?", best["name"],
                                  [(b["name"], "wrong-point") for b in bars] + [(best["height"], "wrong-way-round")], 16))
            if kind == "histogram":
                bars = new["groups"][-1]["bars"]
                bar = max(bars, key=lambda b: number(b["height"]))
                right, total = bar["height"], sum(number(b["height"]) for b in bars)
                wrong = [(b["height"], "wrong-point") for b in bars]
                wrong += [(f"{v:g}", "wrong-count") for v in (number(right) + 1, total, number(right) - 1)]
                found.append((f"How tall will the bar from {bar['from']} to {bar['to']} be{where}?", right, wrong, 28))
        for key, place in PLACES.items():
            if new[key] and new[key] != old[key] and not new["place"]:
                others = [(p, "wrong-label") for p in (*PLACES.values(), "In the legend") if p != place]
                found.append((f"Where will '{new[key]}' appear?", place, others, 10))
        if new["legend"] and old["legend"] is None and len(new["legend"]) > 1:
            names = new["legend"]
            wrong = [names[:1], names[-1:], [w for w in (new["xlabel"], new["title"]) if w] or ["x", "y"], names[::-1]]
            found.append(("What will the legend say?", joined(names), [(joined(w), "wrong-label") for w in wrong], 16))
        if "set_ylim" in code and new["start"] != old["start"]:
            heights = [b["height"] for g in new["groups"] for b in g["bars"]]
            lowest = [min(heights, key=number)] if heights else []
            wrong = [(v, "wrong-start") for v in [old["start"], *lowest, "0", "1", "10"] if v]
            found.append(("Where will the upright axis start?", new["start"], wrong, 18))
    return found
