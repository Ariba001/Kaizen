import matplotlib.pyplot as plt
shops = ["north", "south", "west"]
sales = [95, 99, 93]
fig, ax = plt.subplots()
bars = ax.bar(shops, sales)
ax.set_ylim(90, 100)
ax.set_ylim(0, 110)
ax.bar_label(bars)
ax.set_ylabel("sales in one week")
ax.set_title("All three shops sell about the same")
