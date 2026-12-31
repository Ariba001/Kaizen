import numpy as np

def new_center(points, group, k):
    return points[group == k].mean(axis=0)
