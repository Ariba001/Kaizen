def hit(power, armour):
    damage = power - armour
    if damage < 1:
        damage = 1
    return damage

def critical(power, armour):
    normal = hit(power, armour)
    return normal * 2

health = 50
health -= hit(12, 4)
health -= hit(5, 8)
health -= critical(10, 3)
print(health)
