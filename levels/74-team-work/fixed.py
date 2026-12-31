import torch

def network(x, w1, w2):
    hidden = torch.relu(w1 @ x)
    return w2 @ hidden
