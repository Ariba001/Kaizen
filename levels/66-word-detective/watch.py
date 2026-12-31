import numpy as np
start = np.array([50, 50])
win = np.array([0.8, 0.2])
free = np.array([0.9, 0.4])
work = np.array([0.05, 0.6])
after_win = start * win
after_free = after_win * free
chance = after_free / after_free.sum()
after_work = after_free * work
chance = (after_work / after_work.sum()).round(2)
