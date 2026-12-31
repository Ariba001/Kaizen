import numpy as np

def precision(real, guess):
    caught = (real * guess).sum()
    return caught / real.sum()
