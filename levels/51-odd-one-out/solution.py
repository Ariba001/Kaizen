import numpy as np

def odd_ones(numbers):
    scores = (numbers - numbers.mean()) / numbers.std()
    return numbers[np.abs(scores) > 2]
