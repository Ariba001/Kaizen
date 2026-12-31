import numpy as np

def fires(x, w, bias):
    score = x @ w + bias
    return score > 0
