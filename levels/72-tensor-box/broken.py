import torch

def column_totals(a):
    return a.sum(dim=1)
