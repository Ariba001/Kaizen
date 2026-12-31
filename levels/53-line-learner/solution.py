import numpy as np

def one_step(weight, size, price, rate):
    miss = weight * size - price
    slope = 2 * (miss * size).mean()
    return weight - rate * slope
