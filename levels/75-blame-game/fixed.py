def blame_w1(x, w1, w2, y):
    guess = w2 * w1 * x
    d_guess = 2 * (guess - y)
    return d_guess * w2 * x
