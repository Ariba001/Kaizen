import numpy as np
votes = np.array([[1, 0, 0, 1], [0, 0, 1, 1], [1, 1, 1, 1]])
real = np.array([1, 0, 1, 1])
each = (votes == real).mean(axis=1)
share = votes.mean(axis=0).round(2)
crowd = share > 0.5
right = (crowd == real).mean()
alone = each.max()
print(right > alone)
