import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score
real = np.array([1, 1, 1, 1, 0, 0, 0, 0, 0, 0])
guess = np.array([1, 1, 1, 0, 1, 1, 0, 0, 0, 0])
table = confusion_matrix(real, guess)
accuracy = round(accuracy_score(real, guess), 2)
precision = round(precision_score(real, guess), 2)
recall = round(recall_score(real, guess), 2)
lazy = np.zeros(10, dtype=int)
lazy_accuracy = round(accuracy_score(real, lazy), 2)
lazy_recall = round(recall_score(real, lazy), 2)
