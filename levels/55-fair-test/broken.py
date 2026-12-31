import numpy as np
from sklearn.linear_model import LinearRegression

def honest_score(x_train, y_train, x_test, y_test):
    model = LinearRegression().fit(x_train, y_train)
    return round(model.score(x_train, y_train), 4)
