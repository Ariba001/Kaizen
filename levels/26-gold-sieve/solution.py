import numpy as np

def no_negatives(numbers):
    return np.where(numbers < 0, 0, numbers)
