import numpy as np

def is_overfitting(train_miss, new_miss):
    return new_miss > 2 * train_miss
