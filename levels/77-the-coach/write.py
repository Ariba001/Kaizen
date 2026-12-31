import torch

def coach(start, slope, lr):
    w = torch.tensor(start, requires_grad=True)
    w.grad = torch.tensor(slope)
    # your code here: return the new weight
    pass
