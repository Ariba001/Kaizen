import pandas as pd
people = pd.DataFrame({"id": [1, 2, 3], "name": ["ana", "ben", "cleo"]})
orders = pd.DataFrame({"id": [1, 2, 1, 9], "item": ["pen", "cup", "bag", "hat"]})
both = orders.merge(people, on="id")
kept = orders.merge(people, on="id", how="left")
everyone = people.merge(orders, on="id", how="left")
count = both["name"].value_counts()
print(len(orders), len(both))
