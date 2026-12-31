import numpy as np

def join_nearest(points, a, b):
    to_a = ((points - a) ** 2).sum(axis=1)
    to_b = ((points - b) ** 2).sum(axis=1)
    return (to_b < to_a).astype(int)
