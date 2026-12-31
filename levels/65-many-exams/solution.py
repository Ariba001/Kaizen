import numpy as np

def best_setting(marks):
    return marks.mean(axis=1).argmax()
