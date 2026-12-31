import matplotlib.pyplot as plt

def ranked_chart(names, sold):
    fig, ax = plt.subplots()
    pairs = sorted(zip(sold, names), reverse=True)
    for amount, name in pairs:
        ax.bar(name, amount)
    return ax
