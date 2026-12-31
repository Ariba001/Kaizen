import numpy as np
from sklearn.preprocessing import StandardScaler

def scale(table):
    return (table - table.mean()) / table.std()
