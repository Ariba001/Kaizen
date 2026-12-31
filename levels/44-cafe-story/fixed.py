import matplotlib.pyplot as plt

def two_charts(days, sold):
    fig, axes = plt.subplots(1, 2)
    axes[0].plot(days, sold)
    axes[1].bar(days, sold)
    return fig
