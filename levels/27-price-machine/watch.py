import numpy as np
prices = np.array([4.0, 10.0, 6.0])
amounts = np.array([2, 1, 3])
cost = prices * amounts
total = cost.sum()
sale = prices * 0.5
saved = prices - sale
prices += 1
top = prices.max()
where = prices.argmax()
plain = [1, 2] * 2
array = np.array([1, 2]) * 2
