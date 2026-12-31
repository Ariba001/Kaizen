import matplotlib.pyplot as plt

def heat_chart(hours, temps):
    fig, ax = plt.subplots()
    ax.plot(hours, temps)
    ax.set_title("Today")
    ax.set_ylabel("degrees")
    return ax
