import torch

def last_slope(start, xs):
    w = torch.tensor(start, requires_grad=True)
    for x in xs:
        loss = (w * x) ** 2
        w.grad = None
        loss.backward()
    return w.grad
