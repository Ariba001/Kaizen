import matplotlib.pyplot as plt

def pets_chart(years, cats, dogs):
    fig, ax = plt.subplots()
    ax.plot(years, cats, label="cats")
    ax.plot(years, dogs, label="dogs")
    ax.legend()
    return ax
