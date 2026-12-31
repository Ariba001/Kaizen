import numpy as np
size = np.array([1, 2, 3, 4])
price = np.array([3, 5, 6, 10])
weight = 1
bias = 2
guess = weight * size + bias
miss = guess - price
loss = (miss ** 2).mean()
weight = 2
bias = 1  # start lower
guess = weight * size + bias  # again
loss = ((guess - price) ** 2).mean()
print(weight * 6 + bias)
