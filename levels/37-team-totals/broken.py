import pandas as pd

def points_per_team(games):
    return games.groupby("player")["points"].sum()
