import numpy as np
times = np.array([20, 22, 18, 20, 21, 19, 20, 36])
average = times.mean()
away = times - average
squares = away ** 2
variance = squares.mean()
spread = variance ** 0.5
scores = away / spread
odd = times[np.abs(scores) > 2]
print(odd)
