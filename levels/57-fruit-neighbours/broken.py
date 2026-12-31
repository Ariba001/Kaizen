import numpy as np

def vote(distance, kinds):
    near = distance.argsort()[-3:]
    return kinds[near]
