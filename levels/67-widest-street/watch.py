import numpy as np
from sklearn.svm import SVC
weight = np.array([1, 2, 3, 7, 8, 10])
kinds = np.array([0, 0, 0, 1, 1, 1])
edge_cat = weight[kinds == 0].max()
edge_dog = weight[kinds == 1].min()
street = edge_dog - edge_cat
border = (edge_cat + edge_dog) / 2
model = SVC(kernel="linear", C=1000).fit(weight.reshape(-1, 1), kinds)
held = model.support_vectors_.ravel()
answer = model.predict(np.array([[4.5]]))
