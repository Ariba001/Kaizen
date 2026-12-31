import numpy as np

def crowd_says(votes):
    return votes.mean(axis=0) > 0.5
