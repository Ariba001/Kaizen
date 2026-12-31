import torch

def center(a):
    return a - a.mean(dim=0)
