import pandas as pd

def sold_per_month(sales):
    sales["month"] = pd.to_datetime(sales["date"]).dt.month
    return sales.groupby("month")["sold"].sum()
