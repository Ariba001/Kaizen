class Branch:
    def __init__(self, number):
        self.number = number
        self.left = None
        self.right = None

root = Branch(50)
root.left = Branch(30)
root.right = Branch(70)
root.left.left = Branch(20)
root.left.right = Branch(40)
root.right.left = Branch(60)
target = 40
here = root
looks = 1
while here.number != target:
    if target < here.number:
        here = here.left
    else:
        here = here.right
    looks += 1
print(looks)
