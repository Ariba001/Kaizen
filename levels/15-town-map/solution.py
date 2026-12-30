def can_reach(roads, start, end):
    seen = [start]
    line = [start]
    while line:
        here = line.pop(0)
        for place in roads[here]:
            if place not in seen:
                seen.append(place)
                line.append(place)
    return end in seen
