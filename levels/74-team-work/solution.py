import torch

def layer(x, w, b):
    return torch.relu(w @ x + b)
