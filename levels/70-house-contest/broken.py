import numpy as np
from sklearn.linear_model import LinearRegression

def winner(line_mark, tree_mark):
    if line_mark < tree_mark:
        return "line"
    return "tree"
