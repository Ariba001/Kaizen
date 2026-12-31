import torch
size = torch.tensor([1.0, 2.0])
price = torch.tensor([2.0, 4.0])
weight = torch.tensor(0.0, requires_grad=True)
optimiser = torch.optim.SGD([weight], lr=0.1)
losses = []
for epoch in range(4):
    optimiser.zero_grad()
    guess = weight * size
    loss = ((guess - price) ** 2).mean()
    loss.backward()
    optimiser.step()
    losses.append(round(loss.item(), 2))
print(losses)
