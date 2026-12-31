import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor
rooms = np.arange(1, 13)
garden = np.array([0, 1] * 6)
price = np.array([3, 7, 6, 12, 10, 15, 14, 20, 18, 23, 22, 28])
x = np.column_stack([rooms, garden])
x_train, x_test, y_train, y_test = train_test_split(x, price, test_size=3, random_state=0)
line = make_pipeline(StandardScaler(), LinearRegression())
tree = DecisionTreeRegressor(random_state=0)
line_mark = round(cross_val_score(line, x_train, y_train, cv=3).mean(), 2)
tree_mark = round(cross_val_score(tree, x_train, y_train, cv=3).mean(), 2)
best = line if line_mark > tree_mark else tree
best.fit(x_train, y_train)
final = round(best.score(x_test, y_test), 2)
new = np.array([[6, 0]])
guess = best.predict(new).round(1)
