"""THE TOOLBOX: lists what one part of a level uses, and what it will ask you.

It reads the code without running it, and looks each thing up in the tables
below. The player sees the result as "What's in this part".
"""
import ast
import re

from engine import levels, shell
from engine.charts import told

PYTHON = {
    "print()": "shows something on the screen",
    "len()": "counts how many items there are",
    "range()": "counts through numbers, one by one",
    "reversed()": "goes through a list from the end",
    "list()": "makes a new list from other items",
    "enumerate()": "gives each item together with its position",
    "isinstance()": "checks what kind of value something is",
    "max()": "finds the biggest value",
    "getattr()": "reads a part of an object by its name",
    "setattr()": "changes a part of an object by its name",
    ".append()": "adds an item to the end of a list",
    ".pop()": "takes an item out of a list. pop(0) takes the first one",
    ".upper()": "makes text all capitals",
    ".get()": "looks up a key, with a spare answer if it's missing",
    "np.array()": "makes an array from a list",
    "np.zeros()": "makes an array full of zeros",
    "np.arange()": "makes an array that counts up, like range",
    "np.where()": "picks one of two values for every cell",
    "np.clip()": "keeps every cell between a lowest and a highest value",
    "np.random.default_rng()": "makes a random number machine. The same seed gives the same numbers",
    ".integers()": "gives random whole numbers",
    ".sum()": "adds the cells up. For True and False, it counts the True ones",
    ".mean()": "works out the average",
    ".max()": "finds the biggest cell",
    ".min()": "finds the smallest cell",
    ".argmin()": "says where the smallest cell is",
    ".var()": "the average squared distance from the middle. Its square root is the spread",
    ".argmax()": "says where the biggest cell is",
    ".all()": "is True if every cell is True",
    ".copy()": "makes a separate copy, so the first one stays safe",
    ".round()": "cuts every number to a few decimal places",
    ".reshape()": "puts the same cells into new rows and columns. -1 means 'work it out'",
    ".ravel()": "flattens everything into one row",
    ".astype()": "changes the kind of number inside",
    ".shape": "how many rows and columns there are",
    ".size": "how many cells there are",
    ".dtype": "the kind of number inside",
    ".T": "flips rows and columns",
    "pd.DataFrame()": "makes a table from columns",
    "pd.concat()": "puts one table under another",
    "pd.read_csv()": "reads a table from a file",
    "pd.to_datetime()": "turns text into real dates",
    "io.StringIO()": "makes some text behave like a file",
    ".head()": "takes the first rows",
    ".columns": "the names of the columns",
    ".set_index()": "uses a column as the row labels",
    ".reset_index()": "turns the row labels back into a column",
    ".loc": "picks by label. The end of a slice is included",
    ".iloc": "picks by position. The end of a slice is left out",
    ".isin()": "asks if each value is in a list",
    ".sort_values()": "puts the rows in order",
    ".rename()": "changes the names of columns",
    ".drop()": "removes columns or rows",
    ".str": "uses a text method on every cell of a column",
    ".strip()": "cuts spaces off both ends of some text",
    ".lower()": "makes text all small letters",
    ".isna()": "asks which cells are missing",
    ".dropna()": "removes rows with missing cells",
    ".fillna()": "puts a value into the missing cells",
    ".drop_duplicates()": "removes repeated rows",
    ".groupby()": "sorts the rows into groups",
    ".size()": "counts the rows in each group",
    ".agg()": "works out several things at once",
    ".idxmax()": "gives the label of the biggest value",
    ".merge()": "joins two tables where a column matches",
    ".value_counts()": "counts how often each value appears",
    ".dt": "takes a part of a date, such as the month",
    ".pivot_table()": "groups by two things: one for the rows, one for the columns",
    "plt.subplots()": "makes a figure (the page) and the charts on it",
    "plt.show()": "shows the finished chart",
    ".plot()": "draws a line through points",
    ".scatter()": "draws separate dots",
    ".bar()": "draws one bar for each name",
    ".hist()": "sorts values into ranges and counts them",
    ".set_title()": "writes above the chart",
    ".set_xlabel()": "writes under the chart",
    ".set_ylabel()": "writes beside the upright axis",
    ".set_ylim()": "sets where the upright axis starts and ends",
    ".legend()": "shows which line is which, using the labels",
    ".grid()": "draws faint lines behind the chart",
    ".axhline()": "draws a straight line right across",
    ".bar_label()": "writes the number on every bar",
    ".suptitle()": "gives the whole figure a title",
    "np.linalg.norm()": "measures how long an arrow is",
    "np.abs()": "takes away the minus signs",
    "np.unique()": "gives every value once, in order",
    "np.searchsorted()": "finds the place of each value in a sorted list",
    "np.setdiff1d()": "gives what is in the first array but not in the second",
    "np.vstack()": "puts two tables on top of each other",
    "np.column_stack()": "joins lists side by side, as the columns of a table",
    "np.cumsum()": "adds up step by step",
    "DecisionTreeClassifier()": "a tree of yes-or-no questions that sorts things into kinds",
    "RandomForestClassifier()": "many trees that vote",
    "StandardScaler()": "makes every column equally loud: average 0, spread 1",
    "OneHotEncoder()": "turns words into columns of 0 and 1",
    "make_pipeline()": "joins several steps into one machine",
    "KNeighborsClassifier()": "lets the nearest rows vote on the kind",
    "KNeighborsRegressor()": "takes the average of the nearest rows",
    "cross_val_score()": "holds several exams, and gives one mark for each",
    "SVC()": "a model that builds the widest street between two kinds",
    "KMeans()": "finds groups by itself",
    "PCA()": "squeezes many columns into a few",
    ".transform()": "changes rows with what the tool has learned",
    ".mean_": "the averages the scaler has learned",
    ".support_vectors_": "the examples at the edge of the street",
    ".labels_": "the group of each row",
    ".cluster_centers_": "the middle of each group",
    ".components_": "the directions PCA has found",
    ".explained_variance_ratio_": "how much of the spread each new column keeps",
    "np.exp()": "e to the power of each number. It grows very fast",
    "np.sqrt()": "takes the square root of every cell",
    "np.polyfit()": "finds the best curve through some dots. The last number says how bendy it may be",
    "np.polyval()": "reads the height of that curve at some places",
    ".argsort()": "gives the positions from smallest to biggest",
    ".fit()": "lets the model learn from examples",
    ".predict()": "asks the model for its guesses",
    ".score()": "marks the model. 1.0 is perfect",
    ".coef_": "the weights the model has learned",
    ".intercept_": "the bias the model has learned",
    "LinearRegression()": "a model that draws the best straight line",
    "DecisionTreeRegressor()": "a model that asks yes-or-no questions, and can learn everything by heart",
    "train_test_split()": "mixes the rows and keeps some of them for the test",
    "accuracy_score()": "how many guesses were right, as a part of all",
    "precision_score()": "when it says yes, how often is that true?",
    "recall_score()": "how many of the real ones did it find?",
    "confusion_matrix()": "counts the guesses in a table: real answers down the side, guesses along the top",
    "float()": "turns a value into a decimal number",
    "round()": "cuts a long decimal to a few places",
    ".std()": "works out the spread",
    "torch.tensor()": "makes a tensor: PyTorch's kind of array",
    "torch.ones()": "makes a tensor full of ones",
    "torch.arange()": "makes a tensor that counts up, like range",
    "torch.relu()": "keeps plus numbers, and turns minus numbers into 0",
    "torch.sigmoid()": "squeezes every number to between 0 and 1",
    "torch.clamp()": "keeps every cell above min, or below max",
    "torch.no_grad()": "tells PyTorch to stop watching for a moment",
    "torch.nn.MSELoss()": "makes a loss: the average squared miss",
    "torch.optim.SGD()": "an optimiser: it takes a step against the slope for every weight you give it",
    "loss_fn()": "the loss you made: it says how wrong the guesses are",
    ".backward()": "goes back through all the sums and finds every slope",
    ".grad": "the slope that backward() found",
    ".zero_()": "puts 0 in every cell",
    ".step()": "moves every weight one step against its slope",
    ".zero_grad()": "throws the old slopes away",
    ".item()": "takes the one number out of a tensor",
    ".numel()": "counts all the cells",
    "[ : ]": "takes a slice, from one position up to another",
    "@": "multiplies row by column and adds up",
    "for": "repeats once for each item",
    "while": "repeats as long as its condition is true",
    "if": "runs lines only when its condition is true",
    "def": "makes a function, which is code with a name",
    "return": "hands an answer back from a function",
    "class": "describes a new kind of object",
}
KEYWORDS = {ast.For: "for", ast.While: "while", ast.If: "if",
            ast.FunctionDef: "def", ast.Return: "return", ast.ClassDef: "class"}

SYMBOLS = {
    ">": "sends the words into a file, and wipes it first",
    ">>": "adds the words to the end of a file",
    "|": "hands what one command prints to the next command",
    "*": "stands for any letters in a file name",
    "..": "means the folder above",
}
OPTIONS = {
    "ls -l": "shows the long list, with permissions",
    "mkdir -p": "makes every missing folder in the path",
    "cp -r": "copies a folder and everything in it",
    "head -n": "says how many lines to show",
    "tail -n": "says how many lines to show",
    "wc -l": "counts lines",
    "uniq -c": "counts the repeats",
    "sort -r": "puts the biggest or last first",
    "sort -n": "sorts by number",
    "grep -i": "ignores capital letters",
    "grep -c": "counts the matching lines",
    "grep -v": "shows the lines that don't match",
    "grep -n": "shows line numbers",
    "grep -r": "searches a whole folder",
}


def python_tools(code):
    tree, found = ast.parse(code), {}
    made_here = {n.name: type(n) for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    nodes = [n for n in ast.walk(tree) if hasattr(n, "lineno")]
    called = [n.func for n in nodes if isinstance(n, ast.Call)]     # .size() is not .size
    if any(isinstance(n, ast.Slice) for n in nodes):
        found["[ : ]"] = PYTHON["[ : ]"]
    for node in sorted(nodes, key=lambda n: (n.lineno, n.col_offset)):
        if type(node) in KEYWORDS:
            name = KEYWORDS[type(node)]
            found[name] = PYTHON[name]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.MatMult):
            found["@"] = PYTHON["@"]
        elif isinstance(node, ast.Attribute) and f".{node.attr}" in PYTHON and node not in called:
            found[f".{node.attr}"] = PYTHON[f".{node.attr}"]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            whole = ast.unparse(node.func)
            name = f"{whole}()" if whole.startswith(("np.", "pd.", "io.", "plt.", "torch.")) and "(" not in whole else f".{node.func.attr}()"
            found[name] = PYTHON.get(name, "is something this value can do")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id + "()"
            found[name] = PYTHON.get(name, "makes a new object of that kind"
                                     if made_here.get(node.func.id) is ast.ClassDef
                                     else "is a function made in this program")
    return found


def shell_tools(code):
    found = {}
    for line in code.split("\n"):
        if line.strip().startswith("#"):
            continue
        plain = re.sub(r'"[^"]*"', '""', line)       # ignore words inside quotes
        for part in plain.split("|"):
            words = part.split()
            if not words:
                continue
            name = words[0]
            found[name] = shell.about(name)[1]
            for word in words[1:]:
                if re.fullmatch(r"-[a-z]+", word):
                    for letter in word[1:]:
                        option = f"{name} -{letter}"
                        if option in OPTIONS:
                            found[option] = OPTIONS[option]
        for symbol in (">>", ">", "|", "*", ".."):
            if symbol in plain and not (symbol == ">" and ">>" in plain):
                found[symbol] = SYMBOLS[symbol]
    return found


def tools(language, *codes):
    """Everything used in these pieces of code, each one listed once."""
    found = {}
    for code in codes:
        found.update((shell_tools if language == "shell" else python_tools)(code))
    return [{"name": name, "does": does} for name, does in found.items()]


def call(info, stage, test):
    """The line of Python that runs one test, such as undo(['a', 'b'])."""
    def write(value):
        if info.get("data") == "arrays" and isinstance(value, list):
            return f"np.array({value!r})"
        if info.get("data") == "tensors" and isinstance(value, list):
            return f"torch.tensor({value!r})"
        if info.get("data") == "tables" and isinstance(value, dict):
            return f"pd.DataFrame({value!r})"
        return repr(value)
    return f"{info[stage]['function']}({', '.join(write(a) for a in test['args'])})"


def in_words(want):
    """What a table test expects, without writing out the whole table."""
    if isinstance(want, dict) and "series" in want:
        return ", ".join(f"{label}: {value}" for label, value in want["series"].items())
    if isinstance(want, dict):
        count = len(next(iter(want.values())))
        return f"{count} row{'s' * (count != 1)} with the columns {', '.join(want)}"
    return repr(want)


def test_asks(info, stage):
    """What the tests will try, in words."""
    task = info[stage]
    if info.get("data") == "charts":
        return [f"{call(info, stage, t)} should have\n{told(t['expect'])}" for t in task["tests"]]
    if info.get("data") == "tables":
        return [f"{task['function']}(...) should give {in_words(t['expect'])}" for t in task["tests"]]
    if info["language"] != "shell":
        return [f"{call(info, stage, t)} should give {t['expect']!r}" for t in task["tests"]]
    asks = []
    for test in task["tests"]:
        start = shell.listing(sorted(test["files"]))
        asks.append(f"Start with: {start}\n" + shell.describe_goal(test))
    return asks


def parts(info):
    """For each stage: the tools it uses and the things it asks. Predict makes
    new questions every round, so the browser adds those itself."""
    language, watch = info["language"], levels.read_code(info, "watch")
    cards = info["lesson"]
    return {
        "learn": {"tools": tools(language, *[c["code"] for c in cards]),
                  "asks": [c["ask"] for c in cards]},
        "watch": {"tools": tools(language, watch), "asks": []},
        "predict": {"tools": tools(language, watch), "asks": []},
        "fix": {"tools": tools(language, levels.read_code(info, "broken")),
                "asks": test_asks(info, "fix")},
        # The Write page is almost empty, so list what this level has taught.
        "write": {"tools": tools(language, watch), "asks": test_asks(info, "write")},
    }
