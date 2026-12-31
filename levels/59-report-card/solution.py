import numpy as np

def missed(real, guess):
    return ((real == 1) & (guess == 0)).sum()
