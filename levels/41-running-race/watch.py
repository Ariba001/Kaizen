import matplotlib.pyplot as plt
weeks = [1, 2, 3, 4]
ana = [1, 3, 4, 8]
ben = [2, 4, 5, 6]
fig, ax = plt.subplots()
ax.plot(weeks, ana, label="ana", color="tomato", marker="o")
ax.plot(weeks, ben, label="ben", color="royalblue", linestyle="--")
ax.legend()
ax.set_title("Kilometres each week")
ax.set_xlabel("week")
ax.axhline(5, color="gray")
