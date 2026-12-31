import torch

def my_relu(x):
    return torch.clamp(x, min=0)
