import numpy as np
from sklearn.preprocessing import StandardScaler
people = np.array([[25, 20000], [30, 90000], [60, 21000], [55, 88000]])
new = np.array([[28, 30000]])
away = np.abs(people - new)
wrong = away.sum(axis=1).argmin()
middle = people.mean(axis=0)
spread = people.std(axis=0).round(1)
scaler = StandardScaler().fit(people)
scaled = scaler.transform(people).round(1)
new_scaled = scaler.transform(new).round(1)
near = np.abs(scaled - new_scaled).sum(axis=1).argmin()
