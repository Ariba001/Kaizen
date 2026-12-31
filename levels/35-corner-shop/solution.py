import pandas as pd

def add_full_name(people):
    people["full"] = people["first"] + " " + people["last"]
    return people
