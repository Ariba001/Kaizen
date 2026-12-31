import numpy as np

def train(size, price, turns):
    weight = 0
    for _ in range(turns):
        miss = weight * size - price
        slope = 2 * (miss * size).mean()
        weight = weight - 0.1 * slope
    return weight
