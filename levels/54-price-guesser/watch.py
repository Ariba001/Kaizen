import numpy as np
from sklearn.linear_model import LinearRegression
size = np.array([[1], [2], [3], [4]])
price = np.array([3, 5, 7, 9])
model = LinearRegression()
model.fit(size, price)
weight = round(model.coef_[0], 2)
bias = round(model.intercept_, 2)
new = np.array([[6], [10]])
guess = model.predict(new).round(2)
quality = round(model.score(size, price), 2)
