import numpy as np
grid = np.array([[1, 2, 3], [4, 5, 6]])
plus = grid + 10
row = np.array([10, 20, 30])
with_row = grid + row
column = np.array([[100], [200]])
with_column = grid + column
table = column + row
print(table.shape)
