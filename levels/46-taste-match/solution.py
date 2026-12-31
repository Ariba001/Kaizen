import numpy as np

def best_friend(you, people):
    return (people @ you).argmax()
