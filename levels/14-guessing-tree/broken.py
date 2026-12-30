class Branch:
    def __init__(self, number):
        self.number = number
        self.left = None
        self.right = None

def find(root, target):
    here = root
    while here is not None:
        if here.number == target:
            return True
        if target < here.number:
            here = here.right
        else:
            here = here.left
    return False

# The code below grows the tree for the tests. Leave it as it is.
def grow(numbers):
    root = None
    for number in numbers:
        new, here = Branch(number), root
        if root is None:
            root = new
        while here is not None and here is not new:
            side = "left" if number < here.number else "right"
            if getattr(here, side) is None:
                setattr(here, side, new)
            here = getattr(here, side)
    return root

def contains(numbers, target):
    return find(grow(numbers), target)
