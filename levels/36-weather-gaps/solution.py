import pandas as pd

def complete_rows(table):
    return len(table.dropna())
