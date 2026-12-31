import numpy as np
from sklearn.tree import DecisionTreeClassifier

def split(temp, play, border):
    return play[temp < border].sum()
