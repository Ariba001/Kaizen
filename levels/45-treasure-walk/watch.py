import numpy as np
walk = np.array([3, 1])
swim = np.array([1, 2])
place = walk + swim
back = -place
twice = 2 * walk
gap = place - walk
length = np.linalg.norm(place)
step = place / length
