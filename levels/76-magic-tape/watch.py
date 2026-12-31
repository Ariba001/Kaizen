import torch
x = torch.tensor(2.0)
w1 = torch.tensor(1.0, requires_grad=True)
w2 = torch.tensor(3.0, requires_grad=True)
guess = w2 * w1 * x
loss = (guess - 10) ** 2
loss.backward()
loss = (w2 * w1 * x - 10) ** 2
loss.backward()
w1.grad.zero_()
w2.grad.zero_()
loss = (w2 * w1 * x - 10) ** 2
loss.backward()
with torch.no_grad():
    w1 -= 0.01 * w1.grad
    w2 -= 0.01 * w2.grad
new_loss = (w2 * w1 * x - 10) ** 2
