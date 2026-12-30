plates = []
plates.append("red")
plates.append("blue")
plates.append("green")
top = plates.pop()
plates.append("gold")
next_up = plates[-1]
while plates:
    top = plates.pop()
print(top)
