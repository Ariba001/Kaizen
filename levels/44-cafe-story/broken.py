import matplotlib.pyplot as plt

def two_charts(days, sold):
    fig, axes = plt.subplots(1, 2)
    axes[1].plot(days, sold)
    axes[0].bar(days, sold)
    return fig
