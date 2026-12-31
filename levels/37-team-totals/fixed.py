import pandas as pd

def points_per_team(games):
    return games.groupby("team")["points"].sum()
