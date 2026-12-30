class Clue:
    def __init__(self, place):
        self.place = place
        self.next = None

def count(first):
    here = first
    stops = 0
    while here.next is not None:
        stops += 1
        here = here.next
    return stops

# The code below builds the hunt for the tests. Leave it as it is.
def make_hunt(places):
    first = None
    for place in reversed(places):
        clue = Clue(place)
        clue.next = first
        first = clue
    return first

def count_places(places):
    return count(make_hunt(places))
