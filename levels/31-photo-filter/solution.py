import numpy as np

def black_and_white(photo):
    return np.where(photo > photo.mean(), 255, 0)
