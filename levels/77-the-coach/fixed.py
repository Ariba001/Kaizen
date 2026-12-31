import torch

def one_step(start, x, y):
    w = torch.tensor(start, requires_grad=True)
    optimiser = torch.optim.SGD([w], lr=0.1)
    loss = torch.nn.MSELoss()(w * x, y)
    loss.backward()
    optimiser.step()
    return w
