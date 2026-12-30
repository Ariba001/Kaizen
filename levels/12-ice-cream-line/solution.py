def last_one(names, passes):
    while len(names) > 1:
        for i in range(passes):
            names.append(names.pop(0))
        names.pop(0)
    return names[0]
