import matplotlib.pyplot as plt
fruit = ["apple", "kiwi", "plum"]
sold = [7, 3, 9]
fig, ax = plt.subplots()
ax.bar(fruit, sold)
tall = [120, 135, 150, 160]
heavy = [25, 32, 41, 50]
fig, ax = plt.subplots()  # chart 2
ax.scatter(tall, heavy)
ages = [5, 7, 8, 12, 14, 15, 16, 28]
fig, ax = plt.subplots()  # chart 3
ax.hist(ages, bins=[0, 10, 20, 30])
