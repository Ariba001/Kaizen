import pandas as pd
shop = pd.DataFrame({"item": ["pen", "cup", "bag"], "price": [2, 5, 9], "amount": [6, 1, 3]})
shop["cost"] = shop["price"] * shop["amount"]
total = shop["cost"].sum()
shop["big"] = shop["cost"] > 10
shop["item"] = shop["item"].str.upper()
shop = shop.rename(columns={"amount": "sold"})
shop = shop.drop(columns=["big"])
