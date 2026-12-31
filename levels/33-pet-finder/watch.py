import pandas as pd
pets = pd.DataFrame({"name": ["Rex", "Tom", "Kiki", "Bo"], "age": [5, 3, 1, 7]}, index=["a", "b", "c", "d"])
row = pets.loc["b"]
first = pets.iloc[0]
age = pets.loc["c", "age"]
some = pets.loc["b":"c"]
two = pets.iloc[1:3]
part = pets.loc[["a", "d"], ["name"]]
pets.loc["a", "age"] = 6
print(pets.iloc[-1, 0])
