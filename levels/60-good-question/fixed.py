import numpy as np
from sklearn.tree import DecisionTreeClassifier

def mix(side):
    p = side.mean()
    return 2 * p * (1 - p)
