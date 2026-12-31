import pandas as pd

def find_age(pets, name):
    return pets.set_index("name").loc[name, "age"]
