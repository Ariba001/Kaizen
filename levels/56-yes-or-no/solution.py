import numpy as np

def sigmoid(score):
    return 1 / (1 + np.exp(-score))
