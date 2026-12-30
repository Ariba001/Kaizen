roads = {}
roads["home"] = ["park", "shop"]
roads["park"] = ["home", "lake"]
roads["shop"] = ["home", "lake"]
roads["lake"] = ["park", "shop", "cave"]
roads["cave"] = ["lake"]
steps = {"home": 0}
line = ["home"]
while line:
    here = line.pop(0)
    for place in roads[here]:
        if place not in steps:
            steps[place] = steps[here] + 1
            line.append(place)
print(steps["lake"])
