import matplotlib.pyplot as plt
months = ["jan", "feb", "mar"]
tea = [30, 24, 18]
ice = [5, 12, 20]
heat = [4, 9, 15]
spent = [3, 4, 4, 5, 6, 9]
fig, axes = plt.subplots(2, 2)
axes[0, 0].plot(months, tea)
axes[0, 1].bar(months, ice)
axes[1, 0].scatter(heat, ice)
axes[1, 1].hist(spent, bins=3)
axes[0, 0].set_title("Tea")
axes[0, 1].set_title("Ice cream")
fig.suptitle("Spring at the café")
