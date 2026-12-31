import numpy as np

def mirror(points):
    flip = np.array([[-1, 0], [0, 1]])
    return flip @ points
