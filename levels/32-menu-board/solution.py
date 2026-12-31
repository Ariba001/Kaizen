import pandas as pd

def price_gap(menu):
    return menu["price"].max() - menu["price"].min()
