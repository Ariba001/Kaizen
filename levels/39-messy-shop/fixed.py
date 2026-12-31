import pandas as pd

def clean_items(sales):
    sales["item"] = sales["item"].str.strip().str.lower()
    return sales
