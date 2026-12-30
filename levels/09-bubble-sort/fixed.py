def bubble_sort(bars):
    for end in range(len(bars) - 1, 0, -1):
        for i in range(end):
            if bars[i] > bars[i + 1]:
                bars[i], bars[i + 1] = bars[i + 1], bars[i]
    return bars
