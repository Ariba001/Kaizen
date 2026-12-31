"""THE HINT RULES: each known mistake has one plain explanation."""

MISTAKES = {
    "stale": "That was the value before the line ran. Work out the new value first.",
    "off-by-one": "You were one away. Count the steps slowly, one at a time.",
    "mixed-up": "That value belongs to something else. Find the exact name in the line.",
    "wrong-math": "Right idea, wrong sum. Put the real numbers into the line, then work it out.",
    "flipped": "It's the opposite. Read the comparison aloud using the real values.",
    "wrong-type": "Check what kind of value this line makes.",
    "wrong-order": "The right items, in the wrong order. Check which end is used.",
    "wrong-arrow": "That's a different one. Start where you are now and follow only the arrow this line names.",
    "wrong-shape": "Count rows first, then columns. (2, 3) means 2 rows with 3 numbers in each.",
    "wrong-axis": "That goes along the other direction. axis=0 squashes the rows together, and axis=1 squashes the columns.",
    "wrong-cells": "Those are different cells. Rows come first, counting starts at 0, and the end of a slice is left out.",
    "wrong-rows": "Those aren't the rows this line keeps. Check each row against the line, one at a time.",
    "wrong-group": "Right groups, wrong sum. Check whether the line adds up, counts, averages or takes the biggest.",
    "wrong-join": "Think about the rows with no partner. A normal merge drops them, and how='left' keeps every row of the first table.",
    "wrong-point": "That's the height somewhere else. Find the place in the first list, then take the same place in the second list.",
    "wrong-way-round": "The first list goes along the bottom, and the second list goes up. You read the wrong one.",
    "wrong-chart": "Look at the method name. plot joins points, scatter leaves them apart, bar needs names, and hist counts.",
    "wrong-panel": "In axes[row, column] the row comes first. Row 0 is at the top, and column 0 is on the left.",
    "wrong-count": "Go through the values one by one, and count only those inside this range. The end belongs to the next bar.",
    "wrong-label": "Read the name: x goes along the bottom, y goes up the side, and label= goes in the legend.",
    "wrong-start": "The first number in set_ylim is where the axis starts.",
    "adds-up": "That's only the new slope. PyTorch adds it to the old one, unless you set the slope back to zero first.",
    "uphill": "That's a step up the hill. The step goes against the slope: a minus slope makes the number bigger.",
    "wrong-branch": "Put the current values into the condition. True goes inside the block, False skips it.",
    "wrong-place": "That belongs to a different folder. Find where Byte is standing, then follow the path from there.",
    "wrong-lines": "Those aren't the lines this command picks. Check which end it reads, and what it keeps or drops.",
    "still-there": "Check what stays behind. cp leaves the old file, mv takes it away, and rm deletes it.",
    "replace-or-add": "One arrow > wipes the file first. Two arrows >> add to the end.",
    "wrong-permission": "Read the letters in threes: you, your group, everyone else. r is read, w is write, x is run.",
}

ERRORS = {
    "SyntaxError": "Python can't read this line. Look for a missing colon, bracket or quote.",
    "IndentationError": "The spaces at the start of a line are off. Lines in one block must line up.",
    "TabError": "This mixes tabs and spaces. Use four spaces everywhere.",
    "NameError": "Python doesn't know that name yet. Check the spelling, and that it is set first.",
    "UnboundLocalError": "This variable is used before it gets a value inside the function.",
    "TypeError": "Two kinds of value don't fit together here, such as text and a number.",
    "IndexError": "That position is past the end. A list of 3 items has positions 0, 1 and 2.",
    "KeyError": "There is no key or column with that name. Check the spelling. To take several columns of a table, use two pairs of brackets.",
    "ZeroDivisionError": "Something is being divided by zero.",
    "AttributeError": "This value doesn't have that method. Check what type it is.",
    "RecursionError": "The function never stops calling itself. It needs a case that returns directly.",
    "ModuleNotFoundError": "That library isn't installed. For NumPy and the other data libraries, run ./setup_libs.sh once.",
    "ValueError": "The value has the right type, but it doesn't fit here.",
    "EOFError": "input() isn't available here. Put the value in a variable instead.",
    "TimeUp": "This probably loops forever. Check that something in the loop moves it towards its end.",
    "ShellSyntax": "Bash can't read this. Look for a missing quote, or a | with nothing after it.",
    "ShellTimeUp": "It may be waiting for keys, or going round forever. Programs like nano and top don't work here.",
    "NoBox": "Install it with:  sudo apt install bubblewrap  and then start the game again.",
    "NoCommands": "Type one command on each line, then run the tests.",
    "MissingFunction": "Keep the function name exactly as it was given.",
}

# What the terminal says when a command fails, and what it means.
SHELL = {
    "No such file or directory": "There is nothing with that name here. Check the spelling, and which folder you are in.",
    "command not found": "Linux doesn't know that command. Check the spelling and the spaces.",
    "Permission denied": "You aren't allowed to do that yet. The permissions decide it, and chmod changes them.",
    "Is a directory": "That is a folder, and this command wants a file.",
    "Not a directory": "That is a file, and this command wants a folder.",
    "File exists": "Something with that name is already there.",
    "not specified; omitting directory": "To copy a whole folder, use cp -r.",
    "missing operand": "This command needs a name after it.",
    "missing destination": "This command needs two names: from where, and to where.",
    "are the same file": "The start and the end are the same file.",
    "invalid option": "That command doesn't have that option.",
}


# What NumPy says, and what it means.
ARRAYS = {
    "Expected 2D array": "scikit-learn wants a table: one row for each example. .reshape(-1, 1) turns a list of numbers into one column.",
    "is not fitted yet": "This model hasn't learned anything yet. Call .fit(...) first, and then .predict(...).",
    "inconsistent numbers of samples": "There must be one answer for each row. Check that both have the same length.",
    "does not require grad": "PyTorch wasn't watching these numbers. Make the weight with requires_grad=True.",
    "can require gradients": "PyTorch can only learn with decimal numbers. Write 1.0, not 1.",
    "Can't call numpy() on Tensor": "PyTorch is still watching this tensor. Use .detach().numpy() instead.",
    "leaf Variable that requires grad": "PyTorch is still watching this weight. Change it inside: with torch.no_grad():",
    "backward through the graph a second time": "The path back is thrown away after one backward(). Work out the loss again first.",
    "grad can be implicitly created only for scalar": "backward() needs one number. Turn the losses into one with .mean() or .sum().",
    "must match the size of tensor": "These shapes don't fit together. Line them up from the right: each pair must be equal, or one of them must be 1.",
    "size mismatch": "For @, the columns on the left must match the rows on the right.",
    "could not be broadcast": "These shapes don't fit together. Line them up from the right: each pair must be equal, or one of them must be 1.",
    "cannot reshape": "The new shape needs a different number of cells. Rows times columns must stay the same.",
    "matmul": "For @, the columns on the left must match the rows on the right.",
    "too many indices": "You gave more positions than this array has directions.",
    "truth value of a Series": "A column has many True and False values, so 'and' can't choose. Use & instead, with brackets around each side.",
    "truth value of an array": "An array has many True and False values, so 'if' can't choose. Use .any() or .all(). To join conditions, use & and |, with brackets around each side.",
    "out of bounds": "That position is past the end. Counting starts at 0.",
    "only 0-dimensional arrays": "This wants one number, but you gave it a whole array.",
}


def hint_for_shell(printed):
    for words, meaning in SHELL.items():
        if words in printed:
            return meaning
    return "That command didn't work." if printed.strip() else "That command found nothing."


def hint_for_error(error):
    if error["type"] == "AttributeError" and "NoneType" in error["message"]:
        return "You followed an arrow that points to nothing (None). Check for None first."
    for words, meaning in ARRAYS.items():
        if words in error["message"]:
            return meaning
    return ERRORS.get(error["type"], "Look closely at the line in the error message.")


def hint_for_result(row):
    """Compare a wrong result with the expected one and spot the pattern."""
    if row.get("error"):
        return hint_for_error(row["error"])
    if row.get("chart_hint"):
        return row["chart_hint"]
    got, want = row["got"], row["expected"]
    if row.get("shapes") and row["shapes"][0] != row["shapes"][1]:
        mine, wanted = row["shapes"]
        if got != "None":
            return (f"Your answer has the shape {mine}, but it should be {wanted}." if mine
                    else f"Return an array with the shape {wanted}, not a single value or a list.")
    if row.get("tables") and row["tables"][0] != row["tables"][1] and got != "None":
        mine, wanted = row["tables"]
        return f"You returned {mine or 'a single value'}. It should be {wanted}."
    if got == "None":
        return "Your function returned nothing. Did you forget 'return'?"
    try:
        if abs(float(got) - float(want)) == 1:
            return "You're off by one. Check where your loop starts and stops, and < against <=."
    except ValueError:
        pass
    if got == repr(want) or repr(got) == want:
        return "Right value, wrong type: one is text and the other is a number."
    if {got, want} == {"True", "False"}:
        return "It's the opposite. Check your comparison."
    if got[:1] == "[" == want[:1]:
        if sorted(got) == sorted(want):
            return "You have the right items in the wrong order."
        if len(got) < len(want):
            return "Something is missing from your list. Does the loop reach every item?"
    return "Press 'Watch it run' and find the first step that surprises you."
