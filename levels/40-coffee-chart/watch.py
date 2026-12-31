import matplotlib.pyplot as plt
days = [1, 2, 3, 4, 5]
cups = [2, 3, 1, 5, 4]
fig, ax = plt.subplots()
ax.plot(days, cups)
ax.set_title("Coffee this week")
ax.set_xlabel("day")
ax.set_ylabel("cups")
ax.grid(True)
plt.show()
