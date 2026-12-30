def heal(health, potion):
    health = health + potion
    if health > 100:
        health = 100
    return health
