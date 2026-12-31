"""THE MODEL WATCHER: helps the recorder understand scikit-learn models.

It runs inside the locked box. A model is hard to draw, so we ask it: "what
would you say here, and here, and here?" The answers make a line for the browser.
"""
import sys

import arrays

POINTS = 121


def is_model(obj):
    return type(obj).__module__.startswith("sklearn") and hasattr(obj, "get_params")


def is_trained(model):
    return hasattr(model, "n_features_in_")


def name_of(model):
    kind = type(model).__name__
    return f"a trained {kind}" if is_trained(model) else f"{kind}, not trained yet"


def curves(names):
    """What each trained model says, from the smallest to the biggest x."""
    np = arrays.numpy()
    models = {n: m for n, m in names.items() if not n.startswith("_") and is_model(m) and is_trained(m)}
    if np is None or not models:
        return []
    columns = [a for a in names.values() if arrays.is_array(a) and a.ndim == 2 and a.shape[1] == 1 and a.size
               and a.dtype.kind in "iuf"]         # not words
    if not columns:
        return []
    low, high = min(float(c.min()) for c in columns), max(float(c.max()) for c in columns)
    xs = np.linspace(low - 0.5, high + 0.5, POINTS)
    found = []
    for name, model in models.items():
        if model.n_features_in_ != 1 or not hasattr(model, "predict"):
            continue
        try:
            ys = (model.predict_proba(xs.reshape(-1, 1))[:, 1] if hasattr(model, "predict_proba")
                  else np.ravel(model.predict(xs.reshape(-1, 1))))
            found.append({"name": name, "points": [[round(float(x), 3), round(float(y), 3)] for x, y in zip(xs, ys)]})
        except Exception:
            continue                  # this model can't be drawn as a line
    return found


def load_first(tree):
    """Load the libraries before we start watching, because watching is slow."""
    import ast
    import importlib
    for node in ast.walk(tree):
        wanted = [a.name for a in node.names] if isinstance(node, ast.Import) else (
            [node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
        for name in wanted:
            if name.split(".")[0] in ("sklearn", "numpy", "pandas", "torch"):
                try:
                    importlib.import_module(name)
                except ImportError:
                    pass              # the real line will show the error
