import numpy as np
size = np.array([1, 2, 3])
price = np.array([3, 5, 7])
weight = 0.0
bias = 0.0
losses = []
for turn in range(4):
    miss = weight * size + bias - price
    losses.append(round(float((miss ** 2).mean()), 2))
    slope_w = 2 * (miss * size).mean()
    slope_b = 2 * miss.mean()
    weight = round(weight - 0.1 * slope_w, 2)
    bias = round(bias - 0.1 * slope_b, 2)
print(losses)
