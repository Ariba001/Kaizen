import numpy as np
from sklearn.tree import DecisionTreeClassifier
temp = np.array([5, 10, 18, 22, 25, 35])
play = np.array([0, 0, 1, 1, 1, 0])
border = 15
left = play[temp < border]
right = play[temp >= border]
mix_left = round(2 * left.mean() * (1 - left.mean()), 2)
mix_right = round(2 * right.mean() * (1 - right.mean()), 2)
mix = round((left.size * mix_left + right.size * mix_right) / play.size, 2)
column = temp.reshape(-1, 1)
tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(column, play)
answer = tree.predict(np.array([[20]]))
