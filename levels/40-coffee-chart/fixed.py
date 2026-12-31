import matplotlib.pyplot as plt

def steps_chart(days, steps):
    fig, ax = plt.subplots()
    ax.plot(days, steps)
    return ax
