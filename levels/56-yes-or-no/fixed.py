import numpy as np

def will_pass(hours, weight, bias):
    chance = 1 / (1 + np.exp(-(weight * hours + bias)))
    return chance > 0.5
