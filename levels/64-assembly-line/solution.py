import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def build_and_guess(x, y, new):
    machine = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=1))
    machine.fit(x, y)
    return machine.predict(new)
