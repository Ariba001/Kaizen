import matplotlib.pyplot as plt

def votes_chart(names, votes):
    fig, ax = plt.subplots()
    ax.bar(names, votes)
    ax.set_ylim(45, 85)
    return ax
