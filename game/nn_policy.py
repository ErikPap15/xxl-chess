"""
Root-only policy-guided move ordering.

Calling the network at EVERY search node would be far too slow (~3.7ms
per position vs. a search that can visit thousands of nodes at depth 4+).
Instead: one forward pass on the CURRENT position before the search
starts, to reorder the root's candidate moves. Alpha-beta pruning's
effectiveness depends heavily on how good the FIRST move tried at each
node is -- and root-level ordering, done once, cascades benefit through
the whole tree without paying per-node inference cost. Every node deeper
than the root still uses the existing cheap capture-value ordering.

Fails gracefully: if torch/the checkpoint aren't available, callers get
None back and should fall back to the existing ordering unchanged.

Files used (paths relative to the repository root):
  training/model.py      -- the network definition (XXLChessNet)
  models/checkpoint.pt   -- the trained weights
"""
import os
import sys


def _safe_print(msg):
    """print() that can never crash on a console codepage that can't
    encode some character in the message (e.g. non-ASCII characters in a
    file path, on a Windows console not set to UTF-8). Falls back to an
    ASCII-safe representation instead of raising."""
    try:
        print(msg)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, 'encoding', None) or 'ascii'
        print(msg.encode(enc, errors='backslashreplace').decode(enc, errors='replace'))

def safe_print(msg):
    """Public alias -- logic.py uses this too, for the same reason."""
    _safe_print(msg)

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_THIS_DIR)
MODEL_CODE_DIR = os.path.join(_REPO_ROOT, 'training')                 # model.py
CHECKPOINT_PATH = os.path.join(_REPO_ROOT, 'models', 'checkpoint.pt')  # weights

# loaded lazily on first use, then reused for every later move
_model = None
_load_attempted = False
_load_error = None

# piece name -> integer code (1..11); black pieces get +11 (12..22)
_PIECE_TO_CODE = {p: i + 1 for i, p in enumerate([
    'pawn', 'queen', 'king', 'knight', 'rook', 'bishop',
    'amazon', 'archbishop', 'chancellor', 'camel', 'general'
])}


def _try_load():
    """Import torch + the model and load the weights, once. Any failure is
    recorded in _load_error and the bot simply runs without the network."""
    global _model, _load_attempted, _load_error
    if _load_attempted:
        return
    _load_attempted = True
    try:
        import torch
        sys.path.insert(0, MODEL_CODE_DIR)
        from model import XXLChessNet

        checkpoint_path = CHECKPOINT_PATH
        if not os.path.exists(checkpoint_path):
            raise FileNotFoundError(f"checkpoint.pt not found at {checkpoint_path}")

        m = XXLChessNet()
        ckpt = torch.load(checkpoint_path, map_location='cpu')
        m.load_state_dict(ckpt['model'])
        m.eval()
        _model = m
        _safe_print(f"[nn_policy] Neural net move ordering ACTIVE (loaded from {checkpoint_path})")
    except Exception as e:
        _load_error = e
        _model = None
        _safe_print(f"[nn_policy] Neural net move ordering NOT active -- falling back to "
                     f"the default move ordering. Reason: {type(e).__name__}: {e}")
        _safe_print(f"[nn_policy]   (looked for model.py in {MODEL_CODE_DIR} "
                     f"and the weights at {CHECKPOINT_PATH})")


def available():
    """True if the network loaded successfully (tries to load on first call)."""
    _try_load()
    return _model is not None


def last_load_error():
    """The exception from the last failed load attempt, or None."""
    return _load_error


def _encode_board(white_pieces, white_locations, black_pieces, black_locations, color):
    """Mirrors dataset.py's canonicalize_board exactly -- must stay in sync
    with however the network was trained, or these scores are meaningless."""
    import numpy as np

    board = np.zeros((14, 14), dtype=np.int64)
    for p, (c, r) in zip(white_pieces, white_locations):
        board[r, c] = _PIECE_TO_CODE[p]
    for p, (c, r) in zip(black_pieces, black_locations):
        board[r, c] = _PIECE_TO_CODE[p] + 11

    if color == 'black':
        board = board[::-1, :]
        own_mask = (board >= 12) & (board <= 22)
        opp_mask = (board >= 1) & (board <= 11)
        new_board = np.zeros_like(board)
        new_board[own_mask] = board[own_mask] - 11
        new_board[opp_mask] = board[opp_mask] + 11
        board = new_board

    planes = np.zeros((22, 14, 14), dtype=np.float32)
    for code in range(1, 12):
        planes[code - 1] = (board == code)
    for code in range(12, 23):
        planes[11 + (code - 12)] = (board == code)
    return planes


def _canon_square(col, row, color):
    """(col, row) -> flat square index 0..195 from the mover's point of
    view (rows are flipped for Black, matching _encode_board)."""
    if color == 'black':
        row = 13 - row
    return row * 14 + col


class RootMoveScorer:
    """One forward pass at construction time; cheap lookups after that."""

    def __init__(self, from_logprob, to_logprob, color):
        self.from_logprob = from_logprob
        self.to_logprob = to_logprob
        self.color = color

    def score(self, from_square, to_square):
        """from_square/to_square: (col, row) in real board coordinates.
        Higher = network thinks this move is more likely -- used purely
        for sort ordering, not as a calibrated probability. Combines
        BOTH the from-component and to-component, since different
        candidate moves can come from different pieces (different
        from-squares), and both need to factor into the comparison."""
        fc, fr = from_square
        tc, tr = to_square
        canon_from = _canon_square(fc, fr, self.color)
        canon_to = _canon_square(tc, tr, self.color)
        return float(self.from_logprob[canon_from] + self.to_logprob[canon_to])


def get_root_move_scorer(white_pieces, white_locations, black_pieces, black_locations, color):
    """Returns a RootMoveScorer for the side to move's CURRENT position, or
    None if the network isn't available (caller should fall back to the
    existing ordering). Call ONCE per root position, reuse .score() for
    every candidate move rather than re-running inference per candidate.
    """
    if not available():
        return None

    import torch

    planes = _encode_board(white_pieces, white_locations, black_pieces, black_locations, color)
    x = torch.from_numpy(planes).unsqueeze(0)  # (1, 22, 14, 14)

    with torch.no_grad():
        from_logits, to_logits, _value = _model(x)
        from_logprob = torch.log_softmax(from_logits, dim=1)[0].numpy()
        to_logprob = torch.log_softmax(to_logits, dim=1)[0].numpy()

    return RootMoveScorer(from_logprob, to_logprob, color)
