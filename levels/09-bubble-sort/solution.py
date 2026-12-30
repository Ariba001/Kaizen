def smallest_at(numbers):
    best = 0
    for i in range(len(numbers)):
        if numbers[i] < numbers[best]:
            best = i
    return best
