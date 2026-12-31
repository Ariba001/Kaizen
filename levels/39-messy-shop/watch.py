import pandas as pd
import io
text = "date,item,sold\n2026-01-05, Tea,3\n2026-01-09,tea ,4\n2026-02-02,Cake,\n2026-02-07,TEA,5\n2026-02-07,TEA,5"
sales = pd.read_csv(io.StringIO(text))
sales["item"] = sales["item"].str.strip().str.lower()
sales = sales.drop_duplicates()
sales["sold"] = sales["sold"].fillna(0)
sales["month"] = pd.to_datetime(sales["date"]).dt.month
board = sales.pivot_table(index="item", columns="month", values="sold", aggfunc="sum")
print(board.loc["tea"].sum())
