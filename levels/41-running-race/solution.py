import matplotlib.pyplot as plt

def weather_chart(days, sun, rain):
    fig, ax = plt.subplots()
    ax.plot(days, sun, label="sun")
    ax.plot(days, rain, label="rain")
    ax.legend()
    return ax
