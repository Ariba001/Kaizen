import torch

def leaky(x):
    return torch.relu(x) - 0.1 * torch.relu(-x)
