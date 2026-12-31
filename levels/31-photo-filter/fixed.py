import numpy as np

def brighten(photo):
    photo = photo.astype(int)
    return np.clip(photo + 100, 0, 255)
