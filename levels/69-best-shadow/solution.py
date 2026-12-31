import numpy as np

def columns_needed(kept, goal):
    return (np.cumsum(kept) < goal).sum() + 1
