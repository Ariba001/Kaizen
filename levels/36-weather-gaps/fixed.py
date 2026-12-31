import pandas as pd

def fill_ages(people):
    people["age"] = people["age"].fillna(people["age"].mean())
    return people
