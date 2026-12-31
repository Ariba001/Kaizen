import torch

def learn_and_guess(x, y, epochs, new):
    w = torch.tensor(0.0, requires_grad=True)
    b = torch.tensor(0.0, requires_grad=True)
    optimiser = torch.optim.SGD([w, b], lr=0.1)
    for epoch in range(epochs):
        optimiser.zero_grad()
        loss = ((w * x + b - y) ** 2).mean()
        loss.backward()
        optimiser.step()
    return w * new + b
