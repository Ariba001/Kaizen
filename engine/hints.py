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
    "KeyError": "That key isn't in the dictionary. Check with 'in', or use .get().",
    "ZeroDivisionError": "Something is being divided by zero.",
    "AttributeError": "This value doesn't have that method. Check what type it is.",
    "RecursionError": "The function never stops calling itself. It needs a case that returns directly.",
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


def hint_for_shell(printed):
    for words, meaning in SHELL.items():
        if words in printed:
            return meaning
    return "That command didn't work." if printed.strip() else "That command found nothing."


def hint_for_error(error):
    if error["type"] == "AttributeError" and "NoneType" in error["message"]:
        return "You followed an arrow that points to nothing (None). Check for None first."
    return ERRORS.get(error["type"], "Look closely at the line in the error message.")


def hint_for_result(row):
    """Compare a wrong result with the expected one and spot the pattern."""
    if row.get("error"):
        return hint_for_error(row["error"])
    got, want = row["got"], row["expected"]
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
