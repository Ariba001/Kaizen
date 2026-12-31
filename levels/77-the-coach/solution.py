import torch

def coach(start, slope, lr):
    w = torch.tensor(start, requires_grad=True)
    w.grad = torch.tensor(slope)
    return w - lr * w.grad
