import numpy as np
from sklearn.preprocessing import OneHotEncoder

def lamps(words, names):
    return (words.reshape(-1, 1) == names).astype(int)
