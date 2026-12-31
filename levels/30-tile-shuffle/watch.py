import numpy as np
tiles = np.arange(6)
grid = tiles.reshape(2, 3)
tall = tiles.reshape(3, -1)
flipped = grid.T
flat = flipped.ravel()
weights = np.array([1, 0, 2])
result = grid @ weights
square = grid @ grid.T
