line = ["ana", "ben"]
served = 0
line.append("cat")
first = line.pop(0)
served += 1
line.append("dan")
while len(line) > 1:
    first = line.pop(0)
    served += 1
print(first)
