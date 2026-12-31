def new_w2(x, w1, w2, y, rate):
    h = w1 * x
    guess = w2 * h
    slope = 2 * (guess - y) * h
    return w2 - rate * slope
