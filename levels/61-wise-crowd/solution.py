import numpy as np

def fix_the_guess(guess, price, rate):
    return guess + rate * (price - guess)
