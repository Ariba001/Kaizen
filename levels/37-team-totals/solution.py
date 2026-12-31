import pandas as pd

def busiest_city(visits):
    return visits.groupby("city")["visitors"].sum().idxmax()
