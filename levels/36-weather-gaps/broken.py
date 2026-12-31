import pandas as pd

def fill_ages(people):
    people["age"] = people["age"].fillna(0)
    return people
