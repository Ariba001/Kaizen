import torch
a = torch.tensor([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
double = a * 2
row = a[1]
totals = a.sum(dim=0)
line = a.reshape(-1)
ones = torch.ones(3)
score = a @ ones
number = score[1].item()
