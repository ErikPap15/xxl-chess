"""
parse_pgn.py
Parses XXL chess PGN files into (board_tensor, result) training pairs.
Run this first to generate training data before training the network.

Usage:
    python parse_pgn.py

Output:
    positions.npy  — shape (N, 22, 14, 14) float32
    results.npy    — shape (N,) float32  (+1 white wins, -1 black wins)
"""

import re
import glob
import numpy as np

# ── CONSTANTS ──────────────────────────────────────────────────────────────────
BOARD_SIZE = 14

# Column letter to index (a=13, b=12, ..., n=0)  — matches your board.py
LETT_TO_NUM = {
    'n': 0, 'm': 1, 'l': 2, 'k': 3, 'j': 4, 'i': 5,
    'h': 6, 'g': 7, 'f': 8, 'e': 9, 'd': 10, 'c': 11, 'b': 12, 'a': 13
}

# Piece notation to name
PIECE_NOTATION = {
    'R': 'rook', 'N': 'knight', 'B': 'bishop', 'Q': 'queen',
    'K': 'king', 'A': 'amazon', 'H': 'general', 'E': 'chancellor',
    'C': 'chancellor2', 'M': 'minister', 'D': 'queen'  # D = promoted queen
}

# Channel assignments: 0-10 white, 11-21 black
PIECE_TO_CHANNEL = {
    'white': {
        'pawn': 0, 'knight': 1, 'bishop': 2, 'rook': 3, 'queen': 4,
        'king': 5, 'amazon': 6, 'general': 7, 'chancellor': 8,
        'chancellor2': 9, 'minister': 10
    },
    'black': {
        'pawn': 11, 'knight': 12, 'bishop': 13, 'rook': 14, 'queen': 15,
        'king': 16, 'amazon': 17, 'general': 18, 'chancellor': 19,
        'chancellor2': 20, 'minister': 21
    }
}

# Initial piece layout (col index 0-13)
INITIAL_PIECES = [
    'rook', 'knight', 'bishop', 'general', 'chancellor2', 'minister',
    'amazon', 'king', 'minister', 'chancellor2', 'chancellor', 'bishop',
    'knight', 'rook'
]


# ── BOARD STATE ────────────────────────────────────────────────────────────────
class GameState:
    def __init__(self):
        self.white_pieces = list(INITIAL_PIECES)
        self.black_pieces = list(INITIAL_PIECES)
        self.white_locs = [(i, 0) for i in range(BOARD_SIZE)]   # row 0
        self.black_locs = [(i, 13) for i in range(BOARD_SIZE)]  # row 13
        # add pawns
        self.white_pieces += ['pawn'] * BOARD_SIZE
        self.black_pieces += ['pawn'] * BOARD_SIZE
        self.white_locs  += [(i, 1) for i in range(BOARD_SIZE)]
        self.black_locs  += [(i, 12) for i in range(BOARD_SIZE)]

    def to_tensor(self):
        """Convert board to 22x14x14 tensor (channels first for PyTorch)."""
        tensor = np.zeros((22, BOARD_SIZE, BOARD_SIZE), dtype=np.float32)
        for i, piece in enumerate(self.white_pieces):
            col, row = self.white_locs[i]
            ch = PIECE_TO_CHANNEL['white'].get(piece)
            if ch is not None:
                tensor[ch][row][col] = 1.0
        for i, piece in enumerate(self.black_pieces):
            col, row = self.black_locs[i]
            ch = PIECE_TO_CHANNEL['black'].get(piece)
            if ch is not None:
                tensor[ch][row][col] = 1.0
        return tensor

    def apply_move(self, move_str, color):
        """Apply a move string to the board state."""
        move_str = move_str.strip().rstrip('+#')

        pieces    = self.white_pieces if color == 'white' else self.black_pieces
        locs      = self.white_locs   if color == 'white' else self.black_locs
        e_pieces  = self.black_pieces if color == 'white' else self.white_pieces
        e_locs    = self.black_locs   if color == 'white' else self.white_locs

        # castling
        if move_str in ('O-O', 'O-O-O'):
            return  # skip castling for simplicity — king/rook positions close enough

        # promotion: e.g. k8=D or k7xj8=D
        promoted_to = None
        if '=D' in move_str:
            promoted_to = 'queen'
            move_str = move_str.replace('=D', '')

        # capture flag
        is_capture = 'x' in move_str
        move_str = move_str.replace('x', '')

        # parse move
        # formats: "k2-k4" (pawn), "Ag1-h3" (piece), "k4" (pawn simple)
        dash_match = re.match(r'^([A-Z]?)([a-n])(\d+)-([a-n])(\d+)$', move_str)
        if dash_match:
            piece_letter = dash_match.group(1)
            from_col = LETT_TO_NUM[dash_match.group(2)]
            from_row = int(dash_match.group(3)) - 1
            to_col   = LETT_TO_NUM[dash_match.group(4)]
            to_row   = int(dash_match.group(5)) - 1
        else:
            return  # skip unparseable moves

        from_sq = (from_col, from_row)
        to_sq   = (to_col,   to_row)

        # remove captured piece
        if is_capture and to_sq in e_locs:
            idx = e_locs.index(to_sq)
            e_pieces.pop(idx)
            e_locs.pop(idx)

        # move piece
        if from_sq in locs:
            idx = locs.index(from_sq)
            locs[idx] = to_sq
            if promoted_to:
                pieces[idx] = promoted_to


# ── PGN PARSER ─────────────────────────────────────────────────────────────────
def parse_move_line(line):
    """
    Parse a move line like:
    '1. k2-k4 .. k13-k11'
    '5. Ag1-f3 .. O-O'
    Returns (white_move, black_move) strings or None.
    """
    m = re.match(r'^\d+\.\s+(.+?)\s+\.\.\s+(.+)', line.strip())
    if not m:
        return None, None
    return m.group(1).strip(), m.group(2).strip()


def parse_game(game_text):
    """
    Parse one game into list of (tensor, result) pairs.
    result: +1 white wins, -1 black wins.
    """
    result_match = re.search(r'\[Result "([^"]+)"', game_text)
    if not result_match:
        return []
    result_str = result_match.group(1)
    if result_str == '1-0':
        result = 1.0
    elif result_str == '0-1':
        result = -1.0
    else:
        return []  # skip draws

    state = GameState()
    pairs = []

    for line in game_text.split('\n'):
        line = line.strip()
        if not line or line.startswith('['):
            continue

        white_move, black_move = parse_move_line(line)
        if white_move is None:
            continue

        # record position before white moves
        pairs.append((state.to_tensor(), result))
        state.apply_move(white_move, 'white')

        if black_move and black_move not in ('R', 'T', '*'):
            # record position before black moves
            pairs.append((state.to_tensor(), result))
            state.apply_move(black_move, 'black')

    return pairs


def load_all_games(pgn_files):
    """Load all PGN files, deduplicate, parse into tensors."""
    all_games = {}

    for f in pgn_files:
        print(f"Reading {f}...")
        with open(f, 'r', encoding='utf-8') as fh:
            content = fh.read()
        games = re.split(r'\[GameNr', content)
        for game in games:
            if not game.strip():
                continue
            m = re.search(r'"(\d+)"', game)
            if not m:
                continue
            gid = m.group(1)
            if gid not in all_games:
                all_games[gid] = '[GameNr' + game

    print(f"\nUnique games: {len(all_games)}")

    all_tensors = []
    all_results = []
    errors = 0

    for i, (gid, game) in enumerate(all_games.items()):
        if i % 1000 == 0:
            print(f"  Parsing game {i}/{len(all_games)}...")
        try:
            pairs = parse_game(game)
            for tensor, result in pairs:
                all_tensors.append(tensor)
                all_results.append(result)
        except Exception:
            errors += 1

    print(f"\nTotal positions: {len(all_tensors):,}")
    print(f"Parse errors: {errors}")
    return np.array(all_tensors, dtype=np.float32), np.array(all_results, dtype=np.float32)


# ── MAIN ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import os

    # find all PGN files in same directory
    pgn_files = glob.glob('*.pgn') + glob.glob('data/*.pgn')
    if not pgn_files:
        print("No PGN files found. Put .pgn files in the same directory.")
        exit(1)

    print(f"Found {len(pgn_files)} PGN files")
    positions, results = load_all_games(pgn_files)

    # shuffle
    idx = np.random.permutation(len(positions))
    positions = positions[idx]
    results   = results[idx]

    # save
    np.save('positions.npy', positions)
    np.save('results.npy', results)
    print(f"\nSaved positions.npy ({positions.shape}) and results.npy ({results.shape})")
    print(f"Ready to train!")
