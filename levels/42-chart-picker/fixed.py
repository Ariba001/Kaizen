import matplotlib.pyplot as plt

def sales_chart(names, sold):
    fig, ax = plt.subplots()
    ax.bar(names, sold)
    return ax
