import matplotlib.pyplot as plt

def pets_chart(years, cats, dogs):
    fig, ax = plt.subplots()
    ax.plot(years, cats)
    ax.plot(years, dogs)
    ax.legend()
    return ax
