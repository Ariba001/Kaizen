import matplotlib.pyplot as plt

def age_groups(ages):
    fig, ax = plt.subplots()
    ax.hist(ages, bins=[0, 18, 65, 100])
    return ax
