import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor
size = np.arange(1, 11).reshape(-1, 1)
price = np.array([4, 3, 8, 7, 12, 11, 16, 15, 20, 19])
x_train, x_test, y_train, y_test = train_test_split(size, price, test_size=0.3, random_state=1)
tree = DecisionTreeRegressor(random_state=0).fit(x_train, y_train)
seen = round(tree.score(x_train, y_train), 2)
fresh = round(tree.score(x_test, y_test), 2)
line = LinearRegression().fit(x_train, y_train)
line_fresh = round(line.score(x_test, y_test), 2)
print(line_fresh > fresh)
