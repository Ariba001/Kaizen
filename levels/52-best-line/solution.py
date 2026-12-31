import numpy as np

def find_loss(guess, price):
    return ((guess - price) ** 2).mean()
