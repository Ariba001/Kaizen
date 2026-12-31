import pandas as pd

def add_total(shop):
    shop["total"] = shop["price"] * shop["amount"]
    return shop
