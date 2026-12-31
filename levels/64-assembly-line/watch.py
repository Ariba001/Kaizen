import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
x_train = np.array([[25, 20], [30, 24], [28, 90], [60, 21], [55, 88], [58, 80]])
y_train = np.array([1, 1, 1, 0, 0, 0])
x_test = np.array([[27, 85], [59, 25]])
machine = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=3))
machine.fit(x_train, y_train)
middle = machine[0].mean_.round(1)
guess = machine.predict(x_test)
score = (guess == np.array([1, 0])).mean()
