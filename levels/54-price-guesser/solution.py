import numpy as np
from sklearn.linear_model import LinearRegression

def learn_and_guess(x, y, new):
    model = LinearRegression()
    model.fit(x, y)
    return model.predict(new)
