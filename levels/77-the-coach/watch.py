import torch
size = torch.tensor([1.0, 2.0])
price = torch.tensor([2.0, 4.0])
weight = torch.tensor(0.0, requires_grad=True)
loss_fn = torch.nn.MSELoss()
optimiser = torch.optim.SGD([weight], lr=0.1)
guess = weight * size
loss = loss_fn(guess, price)
loss.backward()
optimiser.step()
optimiser.zero_grad()
loss = loss_fn(weight * size, price)
loss.backward()
optimiser.step()
