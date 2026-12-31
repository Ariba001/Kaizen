x = 2
a = 3 * x
b = a + 1
c = b ** 2
c_per_b = 2 * b
b_per_a = 1
a_per_x = 3
c_per_x = c_per_b * b_per_a * a_per_x
nudge = (3 * (x + 0.001) + 1) ** 2
print(round((nudge - c) / 0.001))
