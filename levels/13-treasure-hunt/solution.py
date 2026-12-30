class Clue:
    def __init__(self, place):
        self.place = place
        self.next = None

def reverse(first):
    behind = None
    here = first
    while here is not None:
        ahead = here.next
        here.next = behind
        behind = here
        here = ahead
    return behind

# The code below builds the hunt for the tests. Leave it as it is.
def make_hunt(places):
    first = None
    for place in reversed(places):
        clue = Clue(place)
        clue.next = first
        first = clue
    return first

def reverse_places(places):
    clue, found = reverse(make_hunt(places)), []
    while clue is not None and len(found) < 100:
        found.append(clue.place)
        clue = clue.next
    return found
