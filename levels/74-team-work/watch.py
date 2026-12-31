import torch
x = torch.tensor([1.0, 2.0])
w1 = torch.tensor([[1.0, 2.0], [3.0, -2.0], [-1.0, 1.0]])
b1 = torch.tensor([0.0, 0.0, 1.0])
total = w1 @ x + b1
hidden = torch.relu(total)
w2 = torch.tensor([2.0, 4.0, -3.0])
b2 = 1.0
out = w2 @ hidden + b2
count = w1.numel() + b1.numel() + w2.numel() + 1
