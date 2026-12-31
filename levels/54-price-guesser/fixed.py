import numpy as np
from sklearn.linear_model import LinearRegression

def price_for(sizes, prices, new):
    model = LinearRegression()
    model.fit(sizes.reshape(-1, 1), prices)
    return model.predict(new)
