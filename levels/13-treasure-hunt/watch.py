class Clue:
    def __init__(self, place):
        self.place = place
        self.next = None

tree = Clue("tree")
rock = Clue("rock")
cave = Clue("cave")
tree.next = rock
rock.next = cave
here = tree
stops = 0
while here is not None:
    stops += 1
    here = here.next
print(stops)
