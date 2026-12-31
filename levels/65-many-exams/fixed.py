import numpy as np

def training_rows(count, test):
    rows = np.arange(count)
    return np.setdiff1d(rows, test)
