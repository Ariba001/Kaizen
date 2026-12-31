import numpy as np
from sklearn.linear_model import LinearRegression
x = np.array([[1], [2], [3], [4], [5], [6]])
y = np.array([2, 5, 5, 9, 9, 13])
rows = np.arange(6)
folds = rows.reshape(3, 2)
scores = []
for test in folds:
    train = np.setdiff1d(rows, test)
    model = LinearRegression().fit(x[train], y[train])
    miss = round(float(np.abs(model.predict(x[test]) - y[test]).mean()), 2)
    scores.append(miss)
average = round(sum(scores) / 3, 2)
