import pandas as pd
diary = pd.DataFrame({"day": ["mon", "tue", "wed", "thu"], "temp": [20, None, 23, 26], "rain": [0, 5, None, 2]})
holes = diary.isna()
print(diary["temp"].isna().sum())
full = diary.dropna()
known = diary.dropna(subset=["temp"])
average = diary["temp"].mean()
fixed = diary.fillna({"temp": average, "rain": 0})
print(len(full), len(fixed))
