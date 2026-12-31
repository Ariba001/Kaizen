import matplotlib.pyplot as plt

def report(names, sold, ages):
    fig, axes = plt.subplots(1, 2)
    axes[0].bar(names, sold)
    axes[0].set_title("Sales")
    axes[1].hist(ages, bins=[0, 20, 40, 60])
    return fig
