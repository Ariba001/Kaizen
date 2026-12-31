import numpy as np
stones = np.array([3, 12, 7, 20, 5, 15])
big = stones > 10
gold = stones[big]
print(big.sum())
odd = stones[stones % 2 == 1]
middle = stones[(stones > 5) & (stones < 15)]
stones[stones < 6] = 0
prize = np.where(stones > 10, 1, 0)
