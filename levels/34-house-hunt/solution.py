import pandas as pd

def top_two(scores):
    return scores.sort_values("points", ascending=False).head(2)
