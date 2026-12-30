def weigh(dolls):
    if dolls == 1:
        return 1
    inside = weigh(dolls - 1)
    return dolls + inside

total = weigh(4)
print(total)
