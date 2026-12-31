def at_least_once(chance, tries):
    return 1 - (1 - chance) ** tries
