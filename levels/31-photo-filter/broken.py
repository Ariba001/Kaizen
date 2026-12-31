import numpy as np

def brighten(photo):
    photo = photo.astype(np.uint8)
    return photo + 100
