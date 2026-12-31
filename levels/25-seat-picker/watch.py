import numpy as np
cinema = np.array([[10, 11, 12, 13], [20, 21, 22, 23], [30, 31, 32, 33]])
one = cinema[1, 2]
row = cinema[0]
column = cinema[:, 1]
block = cinema[1:, 2:]
last = cinema[-1, -1]
block[0, 0] = 99
print(cinema[1, 2])
safe = cinema[0].copy()
safe[0] = 0
