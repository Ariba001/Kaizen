import pandas as pd
games = pd.DataFrame({"team": ["red", "blue", "red", "blue", "red"], "player": ["ana", "ben", "cleo", "dan", "eve"], "points": [4, 7, 5, 1, 9]})
totals = games.groupby("team")["points"].sum()
average = games.groupby("team")["points"].mean()
sizes = games.groupby("team").size()
best = games.groupby("team")["points"].max()
both = games.groupby("team")["points"].agg(["min", "max"])
winner = totals.idxmax()
table = totals.reset_index()
