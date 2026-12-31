import numpy as np
hours = np.array([1, 2, 3, 4, 5])
passed = np.array([0, 0, 1, 1, 1])
weight = 2
bias = -5
score = weight * hours + bias
chance = 1 / (1 + np.exp(-score))
guess = chance > 0.5
right = (guess == passed).mean()
new = weight * 2.5 + bias
maybe = 1 / (1 + np.exp(-new))
