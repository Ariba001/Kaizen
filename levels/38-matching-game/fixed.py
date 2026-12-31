import pandas as pd

def with_prices(orders, prices):
    return orders.merge(prices, on="item", how="left")
