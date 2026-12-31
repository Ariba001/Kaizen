import numpy as np

def crowd_says(votes):
    return votes.mean(axis=1) > 0.5
