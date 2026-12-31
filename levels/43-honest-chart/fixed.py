import matplotlib.pyplot as plt

def votes_chart(names, votes):
    fig, ax = plt.subplots()
    ax.bar(names, votes)
    ax.set_ylim(0, 100)
    return ax
