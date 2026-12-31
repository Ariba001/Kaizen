import numpy as np
from sklearn.preprocessing import OneHotEncoder

def back_to_words(table, names):
    return names[table.argmax(axis=1)]
