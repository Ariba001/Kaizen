import pandas as pd

def cheap_and_big(homes):
    return homes[homes["price"] < 200 and homes["rooms"] >= 3]
