import torch

def train(x, y, epochs):
    w = torch.tensor(0.0, requires_grad=True)
    optimiser = torch.optim.SGD([w], lr=0.1)
    for epoch in range(epochs):
        optimiser.zero_grad()
        loss = ((w * x - y) ** 2).mean()
        loss.backward()
        optimiser.step()
    return w
