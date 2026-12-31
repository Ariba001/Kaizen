import numpy as np

def nearest(points, new):
    return ((points - new) ** 2).sum(axis=1).argmin()
