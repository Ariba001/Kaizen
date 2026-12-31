import numpy as np
from sklearn.preprocessing import OneHotEncoder
city = np.array(["Rome", "Oslo", "Rome", "Cairo"])
names = np.unique(city)
code = np.searchsorted(names, city)
table = (city.reshape(-1, 1) == names).astype(int)
total = table.sum(axis=1)
count = table.sum(axis=0)
coder = OneHotEncoder(sparse_output=False).fit(city.reshape(-1, 1))
fresh = coder.transform(np.array([["Oslo"]]))
