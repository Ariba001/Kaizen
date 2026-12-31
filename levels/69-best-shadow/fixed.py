import numpy as np

def cast(table, direction):
    return (table - table.mean(axis=0)) @ direction
