total = 0
big = 0
for coin in [5, 2, 10, 1]:
    total += coin
    if coin >= 5:
        big += 1
print(total)
