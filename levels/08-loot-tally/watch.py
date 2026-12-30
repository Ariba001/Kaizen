chest = ["gem", "coin", "gem", "coin", "gem"]
tally = {}
for item in chest:
    if item in tally:
        tally[item] += 1
    else:
        tally[item] = 1
kinds = len(tally)
print(kinds)
