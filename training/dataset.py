"""
Loads the extracted (board, move, result) dataset and canonicalizes every
example to the MOVER's perspective (AlphaZero-style): whoever is about to
move always appears as "own" pieces (channels 0-10) with the opponent as
channels 11-21, and the board is rank-flipped so it always looks like the
mover is playing "from the bottom" — regardless of whether they're
actually white or black in the recorded game.

This roughly halves what the network has to learn: one unified notion of
"a good move in this position" instead of separate white-style and
black-style patterns.
"""
import numpy as np
import torch
from torch.utils.data import Dataset

BOARD_SIZE = 14
N_SQUARES = BOARD_SIZE * BOARD_SIZE  # 196
N_PIECE_TYPES = 11  # pawn,queen,king,knight,rook,bishop,amazon,archbishop,chancellor,camel,general


def canonicalize_board(board196, color):
    """board196: (196,) int array, piece codes 0-22 (0 empty, 1-11 white, 12-22 black)
    color: 0=white to move, 1=black to move
    Returns a (22, 14, 14) float32 tensor: channels 0-10 = own pieces,
    channels 11-21 = opponent pieces, spatially rank-flipped if black to move.
    """
    grid = board196.reshape(BOARD_SIZE, BOARD_SIZE)  # [row, col]
    if color == 1:  # black to move: flip ranks, swap color-codes
        grid = grid[::-1, :]
        own_mask = (grid >= 12) & (grid <= 22)
        opp_mask = (grid >= 1) & (grid <= 11)
        new_grid = np.zeros_like(grid)
        new_grid[own_mask] = grid[own_mask] - 11   # black piece -> own code 1-11
        new_grid[opp_mask] = grid[opp_mask] + 11   # white piece -> opp code 12-22
        grid = new_grid

    planes = np.zeros((2 * N_PIECE_TYPES, BOARD_SIZE, BOARD_SIZE), dtype=np.float32)
    for code in range(1, N_PIECE_TYPES + 1):
        planes[code - 1] = (grid == code)
    for code in range(N_PIECE_TYPES + 1, 2 * N_PIECE_TYPES + 1):
        planes[N_PIECE_TYPES + (code - N_PIECE_TYPES - 1)] = (grid == code)
    return planes


def canonicalize_square(sq_idx, color):
    """sq_idx: 0-195, row*14+col. Flip rank if black to move."""
    row, col = divmod(sq_idx, BOARD_SIZE)
    if color == 1:
        row = BOARD_SIZE - 1 - row
    return row * BOARD_SIZE + col


class XXLChessDataset(Dataset):
    """PyTorch Dataset over the .npz file. Each item is
    (board_planes (22,14,14), from_square, to_square, result) with
    everything already canonicalized to the mover's perspective."""

    def __init__(self, npz_path, indices=None):
        d = np.load(npz_path)
        self.boards = d['boards']
        self.froms = d['froms']
        self.tos = d['tos']
        self.colors = d['colors']
        self.results = d['results']
        self.indices = indices if indices is not None else np.arange(len(self.boards))

    def __len__(self):
        return len(self.indices)

    def __getitem__(self, idx):
        i = self.indices[idx]
        color = int(self.colors[i])
        board_planes = canonicalize_board(self.boards[i], color)
        from_sq = canonicalize_square(int(self.froms[i]), color)
        to_sq = canonicalize_square(int(self.tos[i]), color)
        value = float(self.results[i])  # already mover-perspective, no flip needed
        return (
            torch.from_numpy(board_planes),
            torch.tensor(from_sq, dtype=torch.long),
            torch.tensor(to_sq, dtype=torch.long),
            torch.tensor(value, dtype=torch.float32),
        )


def compute_value_class_weights(results):
    """Inverse-frequency weights for the (rare) draw / loss / win classes.
    Uses sqrt(1/freq) rather than raw 1/freq -- softer reweighting so the
    draw class (extremely rare, ~0.2% of examples) doesn't completely
    dominate the loss, while still meaningfully distinguishing win vs
    loss instead of both collapsing to the same clipped floor value."""
    classes = np.array([-1, 0, 1])
    counts = np.array([(results == c).sum() for c in classes], dtype=np.float64)
    counts = np.maximum(counts, 1)
    freq = counts / counts.sum()
    weights = np.sqrt(1.0 / freq)
    weights = weights / weights.mean()
    weights = np.clip(weights, 0.05, 10.0)
    return {int(c): float(w) for c, w in zip(classes, weights)}
