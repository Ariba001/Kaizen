import pandas as pd

def clean_items(sales):
    sales["item"] = sales["item"].str.lower()
    return sales
