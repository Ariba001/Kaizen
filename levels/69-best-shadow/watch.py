import numpy as np
from sklearn.decomposition import PCA
table = np.array([[1, 2], [2, 3], [3, 5], [4, 6], [5, 9]])
middle = table.mean(axis=0)
moved = table - middle
direction = np.array([0.6, 0.8])
shadow = moved @ direction
total = moved.var(axis=0).sum()
part = round(shadow.var() / total, 2)
model = PCA(n_components=1).fit(table)
best = model.components_[0].round(2)
part = round(model.explained_variance_ratio_[0], 2)
