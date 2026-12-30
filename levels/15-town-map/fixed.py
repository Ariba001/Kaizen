def distance(roads, start, end):
    steps = {start: 0}
    line = [start]
    while line:
        here = line.pop(0)
        for place in roads[here]:
            if place not in steps:
                steps[place] = steps[here] + 1
                line.append(place)
    return steps[end]
