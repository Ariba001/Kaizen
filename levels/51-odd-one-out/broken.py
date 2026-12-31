import numpy as np

def z_scores(numbers):
    away = numbers - numbers.mean()
    return away / numbers.mean()
