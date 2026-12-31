import numpy as np
sail = np.array([[0, 2, 0], [0, 0, 1]])
turn = np.array([[0, -1], [1, 0]])
corner = turn @ np.array([2, 0])
turned = turn @ sail
stretch = np.array([[2, 0], [0, 1]])
wide = stretch @ sail
both = stretch @ turn
moved = both @ sail
