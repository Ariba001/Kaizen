def is_balanced(text):
    partner = {")": "(", "]": "[", "}": "{"}
    stack = []
    for bracket in text:
        if bracket not in partner:
            stack.append(bracket)
        elif not stack or stack.pop() != partner[bracket]:
            return False
    return len(stack) == 0
