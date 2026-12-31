import torch

def find_slope(start, x, y):
    w = torch.tensor(start, requires_grad=True)
    loss = ((w * x - y) ** 2).mean()
    loss.backward()
    return w.grad
