import pandas as pd
menu = pd.DataFrame({"food": ["soup", "cake", "tea"], "price": [4, 3, 2]})
print(menu.shape)
prices = menu["price"]
print(prices.max())
average = prices.mean()
names = menu[["food"]]
top = menu.head(2)
titles = list(menu.columns)
board = menu.set_index("food")
