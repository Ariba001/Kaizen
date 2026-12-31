import numpy as np
from sklearn.preprocessing import StandardScaler

def scale_new(old, new):
    scaler = StandardScaler().fit(old)
    return scaler.transform(new)
