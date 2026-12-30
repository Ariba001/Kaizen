bars = [5, 2, 4, 1]
swaps = 0
end = len(bars) - 1
while end > 0:
    for i in range(end):
        if bars[i] > bars[i + 1]:
            bars[i], bars[i + 1] = bars[i + 1], bars[i]
            swaps += 1
    end -= 1
print(swaps)
