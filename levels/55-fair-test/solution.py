import numpy as np
from sklearn.linear_model import LinearRegression

def guess_last_two(x, y):
    model = LinearRegression().fit(x[:-2], y[:-2])
    return model.predict(x[-2:])
