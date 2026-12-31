import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def fair_middle(x_train, x_test):
    return x_train.mean(axis=0)
