import pandas as pd

def total_spent(orders, prices):
    both = orders.merge(prices, on="item")
    return (both["amount"] * both["price"]).sum()
