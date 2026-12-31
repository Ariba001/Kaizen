import numpy as np
points = np.array([[1, 1], [2, 1], [1, 3], [7, 6], [8, 7], [7, 8]])
centers = np.array([[1, 1], [2, 1]])
for turn in range(3):
    to_a = ((points - centers[0]) ** 2).sum(axis=1)
    to_b = ((points - centers[1]) ** 2).sum(axis=1)
    group = (to_b < to_a).astype(int)
    first = points[group == 0].mean(axis=0)
    second = points[group == 1].mean(axis=0)
    centers = np.array([first, second]).round(1)
print(group)
