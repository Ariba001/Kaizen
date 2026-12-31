"""THE SLIP MAKER: works out what you get if you make one small mistake.

For "place = walk + swim" it also works out walk - swim and walk * swim. Those
make good wrong answers. It has its own tiny calculator that knows only numbers
and lists of numbers, so it never runs the player's code.
"""
import ast
import copy
import math

SWAPS = {ast.Add: [ast.Sub, ast.Mult], ast.Sub: [ast.Add], ast.Mult: [ast.Add, ast.Div],
         ast.Div: [ast.Mult], ast.Pow: [ast.Mult]}


class Unknown(Exception):
    """This piece of code is more than the calculator can do."""


def numbers_in(step):
    """Every variable that is a number, a row of numbers or a grid of numbers."""
    found = {}
    for name, value in step["frames"][-1]["vars"].items():
        if value.get("type") in ("int", "float"):
            found[name] = float(value["text"])
        thing = step["heap"].get(str(value.get("ref")))
        if thing and thing["kind"] == "array" and thing["cells"] and len(thing["shape"]) <= 2:
            try:
                cells = [float(c) for c in thing["cells"]]
            except ValueError:
                continue                    # True and False
            wide = thing["shape"][-1]
            found[name] = cells if len(thing["shape"]) == 1 else [
                cells[i:i + wide] for i in range(0, len(cells), wide)]
    return found


def pair_up(work, a, b):
    """Do the work cell by cell. A single number goes with every cell."""
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            raise Unknown
        return [pair_up(work, x, y) for x, y in zip(a, b)]
    if isinstance(a, list):
        return [pair_up(work, x, b) for x in a]
    if isinstance(b, list):
        return [pair_up(work, a, y) for y in b]
    return work(a, b)


def power(a, b):
    if abs(b) > 8 or abs(a) > 10 ** 6:
        raise Unknown
    return a ** b


WORK = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b, ast.FloorDiv: lambda a, b: a // b, ast.Pow: power}


def flat(value):
    return [x for part in value for x in flat(part)] if isinstance(value, list) else [value]


def matmul(a, b):
    if not isinstance(a, list) or not isinstance(b, list):
        raise Unknown
    if isinstance(a[0], list):
        columns = list(zip(*b)) if isinstance(b[0], list) else None
        return [[matmul(row, list(c)) for c in columns] if columns else matmul(row, b) for row in a]
    if isinstance(b[0], list) or len(a) != len(b):
        raise Unknown
    return sum(x * y for x, y in zip(a, b))


def work_out(node, names):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in names:
        return names[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return pair_up(lambda a, _: -a, work_out(node.operand, names), 0)
    if isinstance(node, ast.BinOp):
        a, b = work_out(node.left, names), work_out(node.right, names)
        if isinstance(node.op, ast.MatMult):
            return matmul(a, b)
        if type(node.op) in WORK:
            return pair_up(WORK[type(node.op)], a, b)
    if isinstance(node, ast.Call):
        name = ast.unparse(node.func)
        if name == "round" and node.args:
            digits = int(work_out(node.args[1], names)) if len(node.args) > 1 else 0
            return pair_up(lambda a, _: round(a, digits), work_out(node.args[0], names), 0)
        if name == "np.exp":
            return pair_up(lambda a, _: math.exp(a), work_out(node.args[0], names), 0)
        if name == "torch.relu":
            return pair_up(lambda a, _: max(a, 0.0), work_out(node.args[0], names), 0)
        if name == "np.linalg.norm" and not node.keywords:
            return sum(x * x for x in flat(work_out(node.args[0], names))) ** 0.5
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("sum", "mean") and not node.args + node.keywords:
            cells = flat(work_out(node.func.value, names))
            return sum(cells) / (len(cells) if node.func.attr == "mean" else 1)
    raise Unknown


def versions(tree):
    """The same sum again and again, each time with one small mistake in it."""
    for place, node in enumerate(ast.walk(tree)):
        def changed(edit):
            new = copy.deepcopy(tree)
            edit(list(ast.walk(new))[place])
            return new
        if isinstance(node, ast.BinOp):
            for other in SWAPS.get(type(node.op), []):
                yield changed(lambda n: setattr(n, "op", other()))
            if isinstance(node.op, ast.MatMult):
                yield changed(lambda n: setattr(n, "op", ast.Mult()))       # forgot to add up
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            yield changed(lambda n: setattr(n, "op", ast.UAdd()))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("sum", "mean"):
            yield changed(lambda n: setattr(n.func, "attr", "mean" if node.func.attr == "sum" else "sum"))


def more_slips(node, names):
    """Mistakes that aren't one swapped sign."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.MatMult):
        a, b = work_out(node.left, names), work_out(node.right, names)
        if isinstance(a[0], list):
            yield matmul([list(row) for row in zip(*a)], b)                 # rows and columns mixed up
        else:
            yield a[0] * b[0]                                               # stopped after one pair
            yield sum(a) + sum(b)
            yield sum(abs(x * y) for x, y in zip(a, b))                     # lost a minus sign
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "torch.relu":
        inside = work_out(node.args[0], names)
        yield inside                                                        # forgot to bend
        yield pair_up(lambda a, _: abs(a), inside, 0)                       # flipped instead of 0
        yield pair_up(lambda a, _: min(a, 0.0), inside, 0)                  # kept the wrong side
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "np.linalg.norm" and not node.keywords:
        cells = flat(work_out(node.args[0], names))
        yield sum(abs(x) for x in cells)                                    # walked round the corner
        yield sum(x * x for x in cells)                                     # forgot the square root


def slips(node, step):
    """Wrong results for this line, as numbers or lists of numbers."""
    value = getattr(node, "value", None)
    if not isinstance(node, (ast.Assign, ast.AugAssign, ast.Return)) or value is None:
        return []
    names, found = numbers_in(step), []
    for tree in versions(value):
        try:
            found.append(work_out(tree, names))
        except (Unknown, ZeroDivisionError, OverflowError, TypeError, IndexError):
            continue
    try:
        found += list(more_slips(value, names))
    except (Unknown, TypeError, IndexError):
        pass
    return [f for f in found if not isinstance(f, complex)]
