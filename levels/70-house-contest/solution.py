import numpy as np
from sklearn.linear_model import LinearRegression

def price_model(rooms, garden, price, new):
    x = np.column_stack([rooms, garden])
    model = LinearRegression().fit(x, price)
    return model.predict(new)
