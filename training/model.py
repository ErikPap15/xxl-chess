"""
Small ResNet-style trunk + two heads:
  - policy: two 14x14 logit maps (from-square, to-square), used to guide
    move ordering in the existing minimax search
  - value: scalar in [-1, 1], meant to eventually replace/augment the
    material+PST evaluate() function

Kept deliberately small (6 residual blocks, 64 channels) given the
dataset is ~470k examples, not millions -- a much bigger network would
likely just overfit.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

IN_CHANNELS = 22
BOARD_SIZE = 14
N_SQUARES = BOARD_SIZE * BOARD_SIZE


class ResBlock(nn.Module):
    """Two 3x3 conv + batch-norm layers with a skip connection."""

    def __init__(self, channels):
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, 3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, 3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(channels)

    def forward(self, x):
        residual = x
        out = F.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        return F.relu(out + residual)


class XXLChessNet(nn.Module):
    """Input: (B, 22, 14, 14) piece planes from the mover's point of view.
    Output: (from_logits (B,196), to_logits (B,196), value (B,) in [-1,1])."""

    def __init__(self, channels=64, n_blocks=6):
        super().__init__()
        self.stem_conv = nn.Conv2d(IN_CHANNELS, channels, 3, padding=1, bias=False)
        self.stem_bn = nn.BatchNorm2d(channels)
        self.blocks = nn.ModuleList([ResBlock(channels) for _ in range(n_blocks)])

        # policy head: 1x1 conv straight to 2 spatial logit maps (from, to)
        # -- no big FC layer, keeps parameter count low
        self.policy_conv = nn.Conv2d(channels, 2, kernel_size=1)

        # value head: reduce to 1 channel, then two small FC layers -> tanh
        self.value_conv = nn.Conv2d(channels, 1, kernel_size=1)
        self.value_bn = nn.BatchNorm2d(1)
        self.value_fc1 = nn.Linear(N_SQUARES, 64)
        self.value_fc2 = nn.Linear(64, 1)

    def forward(self, x):
        out = F.relu(self.stem_bn(self.stem_conv(x)))
        for block in self.blocks:
            out = block(out)

        policy = self.policy_conv(out)  # (B, 2, 14, 14)
        from_logits = policy[:, 0].flatten(1)  # (B, 196)
        to_logits = policy[:, 1].flatten(1)    # (B, 196)

        v = F.relu(self.value_bn(self.value_conv(out))).flatten(1)  # (B, 196)
        v = F.relu(self.value_fc1(v))
        value = torch.tanh(self.value_fc2(v)).squeeze(-1)  # (B,)

        return from_logits, to_logits, value

    def param_count(self):
        return sum(p.numel() for p in self.parameters())
