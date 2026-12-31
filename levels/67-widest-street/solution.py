import numpy as np

def street_width(weight, kinds):
    return weight[kinds == 1].min() - weight[kinds == 0].max()
