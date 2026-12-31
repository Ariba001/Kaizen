"""THE TENSOR WATCHER: helps the recorder understand PyTorch.

It runs inside the locked box. A tensor is an array that can also remember its
slope (PyTorch calls it .grad). So we turn each tensor into a normal array, let
arrays.py describe it, and add the slope.
"""
import json
import sys

import arrays


def torch():
    """PyTorch, but only if the player's code has imported it."""
    return sys.modules.get("torch")


def is_tensor(obj):
    lib = torch()
    return lib is not None and hasattr(lib, "Tensor") and isinstance(obj, lib.Tensor)


def is_tool(obj):
    """An optimiser, a loss or a layer: too big to show, so we only show its name."""
    lib = torch()
    return lib is not None and hasattr(lib, "optim") and isinstance(obj, (lib.nn.Module, lib.optim.Optimizer))


def name_of(tool):
    kind = type(tool).__name__
    return f"{kind}, step size {tool.defaults['lr']}" if hasattr(tool, "defaults") else kind


def as_array(tensor):
    lib = torch()
    tensor = tensor.detach().to_dense()              # some tensors store only the cells that aren't 0
    if tensor.dtype == lib.bfloat16:                 # a small number type that NumPy doesn't have
        tensor = tensor.float()
    return tensor.resolve_conj().resolve_neg().numpy()


def slope(tensor):
    """The slope as text. None means that this tensor doesn't collect one."""
    if not (tensor.requires_grad and tensor.is_leaf):
        return None
    if tensor.grad is None:
        return "None"
    cells = as_array(tensor.grad)
    if cells.ndim == 0:
        return arrays.text(cells[()])
    if cells.size > arrays.MAX_CELLS:
        return "[...]"
    return json.dumps((cells.astype(float).round(4) + 0.0).tolist())


def picture_of(tensor):
    """A tensor with one number is a simple value. Others look like arrays."""
    cells, grad = as_array(tensor), slope(tensor)
    if cells.ndim == 0:
        picture = {"type": type(cells.item()).__name__, "text": arrays.text(cells[()])}
    else:
        picture = {**arrays.picture_of(cells), "type": "Tensor"}
    return picture if grad is None else {**picture, "grad": grad}


# ---------- checking answers ----------

def as_input(value):
    return torch().tensor(value) if isinstance(value, list) else value


def shown(value):
    return arrays.shown(as_array(value)) if is_tensor(value) else arrays.shown(value)


def compare(got, want):
    """A wanted list means: a tensor with these numbers."""
    if is_tensor(got):
        return arrays.compare(as_array(got), want)
    row = arrays.compare(got, want)
    if isinstance(want, list):
        row.update(ok=False, shapes=[None, row["shapes"][1]])
    return row
