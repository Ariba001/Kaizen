age = 15
vip = True
price = 40
if age < 12:
    price = price - 30
elif age < 18:
    price = price - 20
elif age >= 65:
    price = price - 15
if vip:
    price = price * 2
can_drink = age >= 18
print(price)
