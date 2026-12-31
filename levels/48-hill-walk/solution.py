def roll_down(x, steps):
    for _ in range(steps):
        slope = 2 * x
        x = x - 0.1 * slope
    return x
