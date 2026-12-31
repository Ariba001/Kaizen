def slope_at(x):
    step = 0.001
    up = (x + step) ** 2 - x ** 2
    return round(up / step, 1)
