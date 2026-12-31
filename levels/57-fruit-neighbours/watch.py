import numpy as np
fruits = np.array([[1, 2], [2, 1], [2, 3], [6, 5], [7, 7], [8, 6]])
kinds = np.array([0, 0, 0, 1, 1, 1])
new = np.array([6, 7])
away = fruits - new
distance = np.sqrt((away ** 2).sum(axis=1)).round(1)
order = distance.argsort()
near = order[:3]
votes = kinds[near]
answer = votes.mean() > 0.5
