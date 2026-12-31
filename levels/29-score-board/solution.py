import numpy as np

def centre(table):
    return table - table.mean(axis=0)
