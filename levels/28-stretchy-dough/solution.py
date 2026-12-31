import numpy as np

def times_table(n):
    numbers = np.arange(1, n + 1)
    return numbers[:, None] * numbers
