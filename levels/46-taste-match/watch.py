import numpy as np
you = np.array([4, 1])
ana = np.array([3, 3])
ben = np.array([-2, 3])
parts = you * ana
score = parts.sum()
same = you @ ana
other = you @ ben
size = np.linalg.norm(you) * np.linalg.norm(ana)
match = same / size
