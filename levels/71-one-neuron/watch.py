import numpy as np
x = np.array([3, 1, 2])
w = np.array([2, 4, -3])
push = x * w
total = push.sum()
bias = -2
score = total + bias
fires = score > 0
x = np.array([3, 1, 4])
score = x @ w + bias
fires = score > 0
