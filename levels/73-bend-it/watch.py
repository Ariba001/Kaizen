import torch
x = torch.arange(-3.0, 4.0)
line = x + 1
again = 2 * line - 1
right = torch.relu(x)
left = torch.relu(-x)
vee = right + left
later = torch.relu(x - 1)
hill = right - 2 * later
