robots = 100
broken = 10
fine = robots - broken
caught = broken * 8 // 10
mistakes = fine * 1 // 10
rings = caught + mistakes
chance = round(rings / robots, 2)
really = round(caught / rings, 2)
print(really)
