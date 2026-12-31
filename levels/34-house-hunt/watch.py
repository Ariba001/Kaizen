import pandas as pd
homes = pd.DataFrame({"town": ["Rome", "Oslo", "Lima", "Cork"], "rooms": [2, 4, 3, 1], "price": [150, 320, 180, 90]})
cheap = homes[homes["price"] < 200]
big = homes[homes["rooms"] >= 3]
both = homes[(homes["price"] < 200) & (homes["rooms"] >= 3)]
near = homes[homes["town"].isin(["Rome", "Cork"])]
ordered = homes.sort_values("price")
best = homes.sort_values("rooms", ascending=False).head(1)
count = (homes["price"] < 200).sum()
