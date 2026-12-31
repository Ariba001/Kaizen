import numpy as np
scores = np.array([[5, 9, 4], [8, 2, 6]])
total = scores.sum()
per_game = scores.sum(axis=0)
per_player = scores.sum(axis=1)
best = scores.max(axis=1)
winner = per_player.argmax()
average = scores.mean(axis=0)
tall = scores.sum(axis=1, keepdims=True)
share = scores / tall
