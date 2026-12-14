"""
board.py — Board class containing all game state and logic.
Replaces the global constants + logic.py approach with a clean encapsulated object.
"""

import random
import time

# ── CONSTANTS ──────────────────────────────────────────────────────────────────
BOARD_SIZE = 14
WHITE_PAWN_START = 1
BLACK_PAWN_START = BOARD_SIZE - 2
WHITE_PROMOTE_ROW = BOARD_SIZE - 7   # row 7
BLACK_PROMOTE_ROW = 6

NUM_TO_LETT = ['n', 'm', 'l', 'k', 'j', 'i', 'h', 'g', 'f', 'e', 'd', 'c', 'b', 'a']

PIECE_LIST       = ['pawn', 'queen', 'king', 'knight', 'rook', 'bishop',
                    'amazon', 'archbishop', 'chancellor', 'camel', 'general']
PIECE_NOTATION   = ['',     'Q',    'K',    'N',      'R',    'B',
                    'A',       'H',           'E',           'C',      'M']

PIECE_VALUES = {
    'pawn': 100, 'knight': 300, 'bishop': 400, 'rook': 600,
    'queen': 1100, 'king': 100000,
    'amazon': 1400, 'archbishop': 800, 'chancellor': 900,
    'general': 600, 'camel': 350,
}

# ── PST HELPERS ────────────────────────────────────────────────────────────────
def _make_pst(rows):
    """Convert 14x14 list-of-lists into {(col,row): value} dict."""
    return {(col, row): rows[row][col]
            for row in range(BOARD_SIZE)
            for col in range(BOARD_SIZE)}

def _mirror(rows):
    """Flip rows vertically for black's perspective."""
    return list(reversed(rows))

# ── PST TABLES ─────────────────────────────────────────────────────────────────
_WHITE_PAWN_ROWS = [
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 2,  2,  3,  3,  4,  4,  4,  4,  4,  4,  3,  3,  2,  2],
    [ 3,  3,  4,  4,  6,  6,  6,  6,  6,  6,  4,  4,  3,  3],
    [ 5,  5,  6,  6,  8,  8,  8,  8,  8,  8,  6,  6,  5,  5],
    [ 7,  7,  8,  8, 10, 10, 10, 10, 10, 10,  8,  8,  7,  7],
    [ 9,  9, 10, 10, 12, 12, 12, 12, 12, 12, 10, 10,  9,  9],
    [25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
]

_KNIGHT_ROWS = [
    [-6, -4, -3, -3, -3, -3, -3, -3, -3, -3, -3, -3, -4, -6],
    [-4, -2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2, -4],
    [-3,  0,  2,  3,  3,  3,  3,  3,  3,  3,  3,  2,  0, -3],
    [-3,  0,  3,  5,  5,  5,  5,  5,  5,  5,  5,  3,  0, -3],
    [-3,  0,  3,  5,  7,  7,  7,  7,  7,  7,  5,  3,  0, -3],
    [-3,  0,  3,  5,  7,  9,  9,  9,  9,  7,  5,  3,  0, -3],
    [-3,  0,  3,  5,  7,  9,  9,  9,  9,  7,  5,  3,  0, -3],
    [-3,  0,  3,  5,  7,  9,  9,  9,  9,  7,  5,  3,  0, -3],
    [-3,  0,  3,  5,  7,  9,  9,  9,  9,  7,  5,  3,  0, -3],
    [-3,  0,  3,  5,  7,  7,  7,  7,  7,  7,  5,  3,  0, -3],
    [-3,  0,  3,  5,  5,  5,  5,  5,  5,  5,  5,  3,  0, -3],
    [-3,  0,  2,  3,  3,  3,  3,  3,  3,  3,  3,  2,  0, -3],
    [-4, -2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2, -4],
    [-6, -4, -3, -3, -3, -3, -3, -3, -3, -3, -3, -3, -4, -6],
]

_BISHOP_ROWS = [
    [-3, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -3],
    [-2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2],
    [-2,  0,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  0, -2],
    [-2,  0,  2,  4,  4,  4,  4,  4,  4,  4,  4,  2,  0, -2],
    [-2,  0,  2,  4,  5,  5,  5,  5,  5,  5,  4,  2,  0, -2],
    [-2,  0,  2,  4,  5,  6,  6,  6,  6,  5,  4,  2,  0, -2],
    [-2,  0,  2,  4,  5,  6,  6,  6,  6,  5,  4,  2,  0, -2],
    [-2,  0,  2,  4,  5,  6,  6,  6,  6,  5,  4,  2,  0, -2],
    [-2,  0,  2,  4,  5,  6,  6,  6,  6,  5,  4,  2,  0, -2],
    [-2,  0,  2,  4,  5,  5,  5,  5,  5,  5,  4,  2,  0, -2],
    [-2,  0,  2,  4,  4,  4,  4,  4,  4,  4,  4,  2,  0, -2],
    [-2,  0,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  0, -2],
    [-2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2],
    [-3, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -3],
]

_WHITE_ROOK_ROWS = [
    [ 0,  0,  0,  2,  2,  2,  2,  2,  2,  2,  2,  0,  0,  0],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2],
    [ 4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4],
    [ 4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4],
    [ 0,  0,  0,  2,  2,  2,  2,  2,  2,  2,  2,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
]

_QUEEN_ROWS = [
    [-4, -2, -2, -1, -1, -1, -1, -1, -1, -1, -1, -2, -2, -4],
    [-2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2],
    [-2,  0,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  0, -2],
    [-1,  0,  2,  3,  3,  3,  3,  3,  3,  3,  3,  2,  0, -1],
    [-1,  0,  2,  3,  5,  5,  5,  5,  5,  5,  3,  2,  0, -1],
    [-1,  0,  2,  3,  5,  6,  6,  6,  6,  5,  3,  2,  0, -1],
    [-1,  0,  2,  3,  5,  6,  6,  6,  6,  5,  3,  2,  0, -1],
    [-1,  0,  2,  3,  5,  6,  6,  6,  6,  5,  3,  2,  0, -1],
    [-1,  0,  2,  3,  5,  6,  6,  6,  6,  5,  3,  2,  0, -1],
    [-1,  0,  2,  3,  5,  5,  5,  5,  5,  5,  3,  2,  0, -1],
    [-1,  0,  2,  3,  3,  3,  3,  3,  3,  3,  3,  2,  0, -1],
    [-2,  0,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  0, -2],
    [-2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2],
    [-4, -2, -2, -1, -1, -1, -1, -1, -1, -1, -1, -2, -2, -4],
]

_WHITE_KING_ROWS = [
    [ 6,  8,  8,  4,  2,  0,  0,  0,  0,  0,  2,  4,  8,  6],
    [ 4,  4,  2,  0, -2, -2, -2, -2, -2, -2,  0,  2,  4,  4],
    [ 2,  2,  0, -2, -4, -4, -4, -4, -4, -4, -2,  0,  2,  2],
    [ 0,  0, -2, -4, -6, -6, -6, -6, -6, -6, -4, -2,  0,  0],
    [-2, -2, -4, -6, -8, -8, -8, -8, -8, -8, -6, -4, -2, -2],
    [-4, -4, -6, -8,-10,-10,-10,-10,-10,-10, -8, -6, -4, -4],
    [-4, -4, -6, -8,-10,-10,-10,-10,-10,-10, -8, -6, -4, -4],
    [-4, -4, -6, -8,-10,-10,-10,-10,-10,-10, -8, -6, -4, -4],
    [-4, -4, -6, -8,-10,-10,-10,-10,-10,-10, -8, -6, -4, -4],
    [-6, -6, -8,-10,-12,-12,-12,-12,-12,-12,-10, -8, -6, -6],
    [-6, -6, -8,-10,-12,-12,-12,-12,-12,-12,-10, -8, -6, -6],
    [-6, -6, -8,-10,-12,-12,-12,-12,-12,-12,-10, -8, -6, -6],
    [-8, -8,-10,-12,-14,-14,-14,-14,-14,-14,-12,-10, -8, -8],
    [-8, -8,-10,-12,-14,-14,-14,-14,-14,-14,-12,-10, -8, -8],
]

_AMAZON_ROWS = [
    [-3, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -3],
    [-1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1, -1],
    [-1,  1,  3,  4,  4,  4,  4,  4,  4,  4,  4,  3,  1, -1],
    [-1,  1,  4,  6,  7,  7,  7,  7,  7,  7,  6,  4,  1, -1],
    [-1,  1,  4,  7,  8,  9,  9,  9,  9,  8,  7,  4,  1, -1],
    [-1,  1,  4,  7,  9, 10, 11, 11, 10,  9,  7,  4,  1, -1],
    [-1,  1,  4,  7,  9, 11, 12, 12, 11,  9,  7,  4,  1, -1],
    [-1,  1,  4,  7,  9, 11, 12, 12, 11,  9,  7,  4,  1, -1],
    [-1,  1,  4,  7,  9, 10, 11, 11, 10,  9,  7,  4,  1, -1],
    [-1,  1,  4,  7,  8,  9,  9,  9,  9,  8,  7,  4,  1, -1],
    [-1,  1,  4,  6,  7,  7,  7,  7,  7,  7,  6,  4,  1, -1],
    [-1,  1,  3,  4,  4,  4,  4,  4,  4,  4,  4,  3,  1, -1],
    [-1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1, -1],
    [-3, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -3],
]

_ARCHBISHOP_ROWS = [
    [-4, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -4],
    [-2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2],
    [-2,  0,  2,  3,  3,  3,  3,  3,  3,  3,  3,  2,  0, -2],
    [-2,  0,  3,  5,  6,  6,  6,  6,  6,  6,  5,  3,  0, -2],
    [-2,  0,  3,  6,  7,  8,  8,  8,  8,  7,  6,  3,  0, -2],
    [-2,  0,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3,  0, -2],
    [-2,  0,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3,  0, -2],
    [-2,  0,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3,  0, -2],
    [-2,  0,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3,  0, -2],
    [-2,  0,  3,  6,  7,  8,  8,  8,  8,  7,  6,  3,  0, -2],
    [-2,  0,  3,  5,  6,  6,  6,  6,  6,  6,  5,  3,  0, -2],
    [-2,  0,  2,  3,  3,  3,  3,  3,  3,  3,  3,  2,  0, -2],
    [-2,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -2],
    [-4, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -2, -4],
]

_CHANCELLOR_ROWS = [
    [ 0,  0,  0,  1,  1,  2,  2,  2,  2,  1,  1,  0,  0,  0],
    [-1,  0,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  0, -1],
    [-1,  0,  1,  2,  3,  3,  3,  3,  3,  3,  2,  1,  0, -1],
    [-1,  0,  1,  5,  5,  5,  5,  5,  5,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  7,  7,  7,  7,  7,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  7,  8,  8,  8,  7,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  7,  8,  8,  8,  7,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  7,  8,  8,  8,  7,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  7,  8,  8,  8,  7,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  7,  7,  7,  7,  7,  5,  3,  1,  0, -1],
    [-1,  0,  1,  5,  5,  5,  5,  5,  5,  5,  3,  1,  0, -1],
    [-1,  0,  1,  2,  3,  3,  3,  3,  3,  3,  2,  1,  0, -1],
    [-1,  0,  1,  1,  1,  1,  1,  1,  1,  1,  1,  1,  0, -1],
    [ 0,  0,  0,  1,  1,  2,  2,  2,  2,  1,  1,  0,  0,  0],
]

_WHITE_GENERAL_ROWS = [
    [ 2,  3,  3,  2,  1,  0,  0,  0,  0,  0,  1,  2,  3,  2],
    [ 1,  2,  3,  3,  2,  1,  1,  1,  1,  1,  2,  3,  2,  1],
    [ 0,  1,  2,  4,  4,  3,  3,  3,  3,  3,  4,  2,  1,  0],
    [ 0,  1,  2,  4,  6,  5,  5,  5,  5,  5,  4,  2,  1,  0],
    [-1,  0,  1,  3,  5,  7,  7,  7,  7,  5,  3,  1,  0, -1],
    [-2, -1,  0,  2,  4,  6,  7,  7,  6,  4,  2,  0, -1, -2],
    [-3, -2, -1,  1,  3,  5,  6,  6,  5,  3,  1, -1, -2, -3],
    [-4, -3, -2,  0,  2,  4,  5,  5,  4,  2,  0, -2, -3, -4],
    [-5, -4, -3, -1,  1,  3,  4,  4,  3,  1, -1, -3, -4, -5],
    [-6, -5, -4, -2,  0,  2,  3,  3,  2,  0, -2, -4, -5, -6],
    [-6, -5, -4, -2,  0,  1,  2,  2,  1,  0, -2, -4, -5, -6],
    [-6, -5, -4, -3, -1,  0,  1,  1,  0, -1, -3, -4, -5, -6],
    [-7, -6, -5, -4, -2, -1,  0,  0, -1, -2, -4, -5, -6, -7],
    [-8, -7, -6, -5, -3, -2, -1, -1, -2, -3, -5, -6, -7, -8],
]

_CAMEL_ROWS = [
    [-8, -6, -5, -4, -4, -4, -4, -4, -4, -4, -4, -5, -6, -8],
    [-6, -4, -3, -2, -2, -2, -2, -2, -2, -2, -2, -3, -4, -6],
    [-5, -3,  0,  2,  3,  3,  3,  3,  3,  3,  2,  0, -3, -5],
    [-4, -2,  2,  5,  6,  7,  7,  7,  7,  6,  5,  2, -2, -4],
    [-4, -2,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3, -2, -4],
    [-4, -2,  3,  7,  9, 10, 11, 11, 10,  9,  7,  3, -2, -4],
    [-4, -2,  3,  7,  9, 11, 12, 12, 11,  9,  7,  3, -2, -4],
    [-4, -2,  3,  7,  9, 11, 12, 12, 11,  9,  7,  3, -2, -4],
    [-4, -2,  3,  7,  9, 10, 11, 11, 10,  9,  7,  3, -2, -4],
    [-4, -2,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3, -2, -4],
    [-4, -2,  2,  5,  6,  7,  7,  7,  7,  6,  5,  2, -2, -4],
    [-5, -3,  0,  2,  3,  3,  3,  3,  3,  3,  2,  0, -3, -5],
    [-6, -4, -3, -2, -2, -2, -2, -2, -2, -2, -2, -3, -4, -6],
    [-8, -6, -5, -4, -4, -4, -4, -4, -4, -4, -4, -5, -6, -8],
]

# Build lookup dicts: WHITE_PST[piece][(col,row)] = score
WHITE_PST = {
    'pawn':       _make_pst(_WHITE_PAWN_ROWS),
    'knight':     _make_pst(_KNIGHT_ROWS),
    'bishop':     _make_pst(_BISHOP_ROWS),
    'rook':       _make_pst(_WHITE_ROOK_ROWS),
    'queen':      _make_pst(_QUEEN_ROWS),
    'king':       _make_pst(_WHITE_KING_ROWS),
    'amazon':     _make_pst(_AMAZON_ROWS),
    'archbishop': _make_pst(_ARCHBISHOP_ROWS),
    'chancellor': _make_pst(_CHANCELLOR_ROWS),
    'general':    _make_pst(_WHITE_GENERAL_ROWS),
    'camel':      _make_pst(_CAMEL_ROWS),
}

BLACK_PST = {
    'pawn':       _make_pst(_mirror(_WHITE_PAWN_ROWS)),
    'knight':     _make_pst(_KNIGHT_ROWS),
    'bishop':     _make_pst(_BISHOP_ROWS),
    'rook':       _make_pst(_mirror(_WHITE_ROOK_ROWS)),
    'queen':      _make_pst(_QUEEN_ROWS),
    'king':       _make_pst(_mirror(_WHITE_KING_ROWS)),
    'amazon':     _make_pst(_AMAZON_ROWS),
    'archbishop': _make_pst(_ARCHBISHOP_ROWS),
    'chancellor': _make_pst(_CHANCELLOR_ROWS),
    'general':    _make_pst(_mirror(_WHITE_GENERAL_ROWS)),
    'camel':      _make_pst(_CAMEL_ROWS),
}


# ══════════════════════════════════════════════════════════════════════════════
class Board:
    """
    Encapsulates the entire game state.
    Pass a Board instance to all logic and AI functions — no global state needed.
    """

    INITIAL_PIECES = [
        'rook', 'knight', 'bishop', 'chancellor', 'camel', 'general',
        'king', 'amazon', 'general', 'camel', 'archbishop', 'bishop',
        'knight', 'rook',
        'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn',
        'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn',
    ]

    def __init__(self):
        self.reset()

    # ── SETUP ──────────────────────────────────────────────────────────────────
    def reset(self):
        self.white_pieces    = list(self.INITIAL_PIECES)
        self.black_pieces    = list(self.INITIAL_PIECES)
        self.white_locations = ([(i, 0) for i in range(BOARD_SIZE)] +
                                [(i, 1) for i in range(BOARD_SIZE)])
        self.black_locations = ([(i, 13) for i in range(BOARD_SIZE)] +
                                [(i, 12) for i in range(BOARD_SIZE)])

        self.captured_white = []   # pieces white has captured
        self.captured_black = []   # pieces black has captured

        self.white_king_moved = False
        self.black_king_moved = False
        self.white_rook_moved = {'left': False, 'right': False}
        self.black_rook_moved = {'left': False, 'right': False}

        self.game_over = False
        self.winner    = ''

        # recompute pseudo-legal options
        self._refresh_options()

    # ── COPY (for AI search — no deepcopy overhead) ────────────────────────────
    def copy(self):
        b = Board.__new__(Board)
        b.white_pieces    = self.white_pieces[:]
        b.black_pieces    = self.black_pieces[:]
        b.white_locations = self.white_locations[:]
        b.black_locations = self.black_locations[:]
        b.captured_white  = self.captured_white[:]
        b.captured_black  = self.captured_black[:]
        b.white_king_moved = self.white_king_moved
        b.black_king_moved = self.black_king_moved
        b.white_rook_moved = dict(self.white_rook_moved)
        b.black_rook_moved = dict(self.black_rook_moved)
        b.game_over = self.game_over
        b.winner    = self.winner
        b.white_options = [list(m) for m in self.white_options]
        b.black_options = [list(m) for m in self.black_options]
        return b

    # ── OPTION REFRESH ─────────────────────────────────────────────────────────
    def _refresh_options(self):
        self.white_options = self._check_options(self.white_pieces,
                                                  self.white_locations, 'white')
        self.black_options = self._check_options(self.black_pieces,
                                                  self.black_locations, 'black')

    # ── ACCESSORS (color-agnostic) ─────────────────────────────────────────────
    def pieces(self, color):
        return self.white_pieces if color == 'white' else self.black_pieces

    def locations(self, color):
        return self.white_locations if color == 'white' else self.black_locations

    def options(self, color):
        return self.white_options if color == 'white' else self.black_options

    def enemy_color(self, color):
        return 'black' if color == 'white' else 'white'

    # ── MOVE GENERATION ────────────────────────────────────────────────────────
    def _check_options(self, pieces, locations, color, check_king_safety=True):
        all_moves = []
        for i, piece in enumerate(pieces):
            loc = locations[i]
            if piece == 'pawn':        moves = self._pawn(loc, color)
            elif piece == 'rook':      moves = self._slider(loc, color, [(1,0),(-1,0),(0,1),(0,-1)])
            elif piece == 'knight':    moves = self._leaper(loc, color, [(1,2),(1,-2),(2,1),(2,-1),(-1,2),(-1,-2),(-2,1),(-2,-1)])
            elif piece == 'bishop':    moves = self._slider(loc, color, [(1,1),(-1,1),(1,-1),(-1,-1)])
            elif piece == 'queen':     moves = self._slider(loc, color, [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)])
            elif piece == 'king':      moves = self._king(loc, color, check_king_safety)
            elif piece == 'amazon':    moves = self._slider(loc, color, [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]) + \
                                               self._leaper(loc, color, [(1,2),(1,-2),(2,1),(2,-1),(-1,2),(-1,-2),(-2,1),(-2,-1)])
            elif piece == 'archbishop':moves = self._slider(loc, color, [(1,1),(-1,1),(1,-1),(-1,-1)]) + \
                                               self._leaper(loc, color, [(1,2),(1,-2),(2,1),(2,-1),(-1,2),(-1,-2),(-2,1),(-2,-1)])
            elif piece == 'chancellor':moves = self._slider(loc, color, [(1,0),(-1,0),(0,1),(0,-1)]) + \
                                               self._leaper(loc, color, [(1,2),(1,-2),(2,1),(2,-1),(-1,2),(-1,-2),(-2,1),(-2,-1)])
            elif piece == 'general':   moves = self._leaper(loc, color, [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(-1,-1),(0,-1),(1,-1)]) + \
                                               self._leaper(loc, color, [(1,2),(1,-2),(2,1),(2,-1),(-1,2),(-1,-2),(-2,1),(-2,-1)])
            elif piece == 'camel':     moves = self._leaper(loc, color, [(1,3),(1,-3),(3,1),(3,-1),(-1,3),(-1,-3),(-3,1),(-3,-1)])
            else:                      moves = []
            all_moves.append(moves)
        return all_moves

    def _slider(self, pos, color, directions):
        friends = set(self.locations(color))
        enemies = set(self.locations(self.enemy_color(color)))
        moves = []
        for dx, dy in directions:
            step = 1
            while True:
                nx, ny = pos[0] + dx * step, pos[1] + dy * step
                if not (0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE):
                    break
                sq = (nx, ny)
                if sq in friends:
                    break
                moves.append(sq)
                if sq in enemies:
                    break
                step += 1
        return moves

    def _leaper(self, pos, color, offsets):
        friends = set(self.locations(color))
        moves = []
        for dx, dy in offsets:
            sq = (pos[0] + dx, pos[1] + dy)
            if 0 <= sq[0] < BOARD_SIZE and 0 <= sq[1] < BOARD_SIZE and sq not in friends:
                moves.append(sq)
        return moves

    def _pawn(self, pos, color):
        moves = []
        direction   = 1 if color == 'white' else -1
        start_row   = WHITE_PAWN_START if color == 'white' else BLACK_PAWN_START
        enemies     = set(self.locations(self.enemy_color(color)))
        friends     = set(self.locations(color))

        one = (pos[0], pos[1] + direction)
        if 0 <= one[1] < BOARD_SIZE and one not in friends and one not in enemies:
            moves.append(one)
            two = (pos[0], pos[1] + 2 * direction)
            if pos[1] == start_row and two not in friends and two not in enemies:
                moves.append(two)

        for dx in (-1, 1):
            cap = (pos[0] + dx, pos[1] + direction)
            if cap in enemies and 0 <= cap[0] < BOARD_SIZE:
                moves.append(cap)
        return moves

    def _king(self, pos, color, check_safety=True):
        friends = set(self.locations(color))
        e_pieces = self.pieces(self.enemy_color(color))
        e_locs   = self.locations(self.enemy_color(color))
        king_moved  = self.white_king_moved if color == 'white' else self.black_king_moved
        rook_moved  = self.white_rook_moved if color == 'white' else self.black_rook_moved
        back_row    = 0 if color == 'white' else BOARD_SIZE - 1
        moves = []

        for dx, dy in [(1,0),(1,1),(1,-1),(-1,0),(-1,1),(-1,-1),(0,1),(0,-1)]:
            sq = (pos[0]+dx, pos[1]+dy)
            if not (0 <= sq[0] < BOARD_SIZE and 0 <= sq[1] < BOARD_SIZE):
                continue
            if sq in friends:
                continue
            if check_safety and self._square_attacked(sq, e_pieces, e_locs, self.enemy_color(color)):
                continue
            moves.append(sq)

        if check_safety and not king_moved:
            if not self._square_attacked(pos, e_pieces, e_locs, self.enemy_color(color)):
                all_locs = set(self.white_locations) | set(self.black_locations)
                all_locs.discard(pos)  # don't count king itself

                # amazon-side castle (right) — rook at col 13, king at col 6
                # ALL squares between king and rook must be empty
                if not rook_moved['right']:
                    between = [(c, back_row) for c in range(pos[0]+1, BOARD_SIZE-1)]
                    king_path = [(c, back_row) for c in range(pos[0]+1, pos[0]+6)]  # all 5 squares king passes
                    if all(p not in all_locs for p in between):
                        if not any(self._square_attacked(p, e_pieces, e_locs,
                                   self.enemy_color(color)) for p in king_path):
                            moves.append((pos[0]+5, back_row))

                # king-side castle (left) — king travels from col 6 to col 1
                if not rook_moved['left']:
                    between = [(c, back_row) for c in range(1, pos[0])]
                    king_path = [(c, back_row) for c in range(pos[0]-5, pos[0])]  # all 5 squares king passes
                    if all(p not in all_locs for p in between):
                        if not any(self._square_attacked(p, e_pieces, e_locs,
                                   self.enemy_color(color)) for p in king_path):
                            moves.append((pos[0]-5, back_row))
        return moves

    def _square_attacked(self, square, e_pieces, e_locs, e_color):
        for moves in self._check_options(e_pieces, e_locs, e_color, check_king_safety=False):
            if square in moves:
                return True
        return False

    # ── LEGAL MOVE FILTER (pin / check filter) ─────────────────────────────────
    def legal_moves_for(self, piece_index, color):
        pieces   = self.pieces(color)
        locs     = self.locations(color)
        e_pieces = self.pieces(self.enemy_color(color))
        e_locs   = self.locations(self.enemy_color(color))
        
        # recompute raw moves from current position, not cached options
        raw = self._check_options(pieces, locs, color, check_king_safety=False)[piece_index]
        
        legal = []
        orig  = locs[piece_index]

        for move in raw:
            locs[piece_index] = move
            captured = None
            if move in e_locs:
                idx = e_locs.index(move)
                captured = (e_pieces[idx], e_locs[idx])
                e_pieces.pop(idx)
                e_locs.pop(idx)

            if not self._king_in_check(color, pieces, locs, e_pieces, e_locs):
                legal.append(move)

            locs[piece_index] = orig
            if captured:
                e_pieces.insert(idx, captured[0])
                e_locs.insert(idx, captured[1])

        return legal

    def _king_in_check(self, color, pieces, locs, e_pieces, e_locs):
        if 'king' not in pieces:
            return False
        king_pos = locs[pieces.index('king')]
        e_color  = self.enemy_color(color)
        for moves in self._check_options(e_pieces, e_locs, e_color, check_king_safety=False):
            if king_pos in moves:
                return True
        return False

    def king_in_check(self, color):
        pieces = self.pieces(color)
        locs   = self.locations(color)
        ep     = self.pieces(self.enemy_color(color))
        el     = self.locations(self.enemy_color(color))
        return self._king_in_check(color, pieces, locs, ep, el)

    def all_legal_moves(self, color):
        """Returns list of (piece_index, move) tuples — all legal moves."""
        result = []
        for i in range(len(self.pieces(color))):
            for move in self.legal_moves_for(i, color):
                result.append((i, move))
        return result

    def all_legal_moves_fast(self, color):
        """
        No pin checking, no king safety — for use inside minimax only.
        Illegal moves get punished naturally when opponent captures king.
        """
        result = []
        options = self._check_options(self.pieces(color), self.locations(color), color,
                                      check_king_safety=False)
        for i, moves in enumerate(options):
            for move in moves:
                result.append((i, move))
        return result

    def has_legal_moves(self, color):
        for i in range(len(self.pieces(color))):
            if self.legal_moves_for(i, color):
                return True
        return False

    def is_checkmate(self, color):
        return self.king_in_check(color) and not self.has_legal_moves(color)

    def is_stalemate(self, color):
        return not self.king_in_check(color) and not self.has_legal_moves(color)

    # ── MAKE MOVE ──────────────────────────────────────────────────────────────
    def make_move(self, piece_index, target, color, simulation=False):
        """
        Execute a move. Returns notation string (or '' for simulation).
        simulation=True skips notation, checkmate check, and UI state changes.
        """
        pieces    = self.pieces(color)
        locs      = self.locations(color)
        e_pieces  = self.pieces(self.enemy_color(color))
        e_locs    = self.locations(self.enemy_color(color))
        e_cap     = self.captured_white if color == 'black' else self.captured_black

        piece    = pieces[piece_index]
        old_pos  = locs[piece_index]
        old_x    = old_pos[0]
        old_y    = old_pos[1]
        captured = None
        is_capture = False

        # ── castling rook move ──
        castle_type = None
        if piece == 'king' and abs(target[0] - old_x) == 5:
            castle_type = 'O-O-O' if target[0] > old_x else 'O-O'
            if target[0] > old_x:  # amazon-side
                rook_from = (BOARD_SIZE - 1, old_y)
                rook_to   = (old_x + 4,      old_y)
            else:                   # king-side
                rook_from = (0,       old_y)
                rook_to   = (old_x - 4, old_y)
            ri = locs.index(rook_from)
            locs[ri] = rook_to

        # ── track castling rights ──
        if piece == 'king':
            if color == 'white': self.white_king_moved = True
            else:                self.black_king_moved = True
        elif piece == 'rook':
            rm = self.white_rook_moved if color == 'white' else self.black_rook_moved
            if old_x == 0:              rm['left']  = True
            elif old_x == BOARD_SIZE-1: rm['right'] = True

        # ── capture ──
        if target in e_locs:
            is_capture = True
            idx = e_locs.index(target)
            captured = e_pieces[idx]
            # track if captured rook (loses castling rights)
            if captured == 'rook':
                rm = self.black_rook_moved if color == 'white' else self.white_rook_moved
                cx = e_locs[idx][0]
                if cx == 0:              rm['left']  = True
                elif cx == BOARD_SIZE-1: rm['right'] = True
            e_cap.append(captured)
            e_pieces.pop(idx)
            e_locs.pop(idx)

        # ── move piece ──
        locs[piece_index] = target

        # ── pawn promotion (always queen in simulation) ──
        promoted = False
        if piece == 'pawn':
            if color == 'white' and target[1] == WHITE_PROMOTE_ROW:
                pieces[piece_index] = 'queen'
                promoted = True
            elif color == 'black' and target[1] == BLACK_PROMOTE_ROW:
                pieces[piece_index] = 'queen'
                promoted = True

        # ── refresh options 
        self._refresh_options()

        # ── checkmate detection (skip in simulation for speed) ──
        if not simulation:
            ec = self.enemy_color(color)
            if self.is_checkmate(ec):
                self.winner    = color
                self.game_over = True
            elif self.is_stalemate(ec):
                self.winner    = 'draw'
                self.game_over = True

        # ── build notation ──
        if simulation:
            return ''

        return self._notation(color, piece, target, old_x,
                               is_capture, promoted, castle_type)

    # ── NOTATION ───────────────────────────────────────────────────────────────
    def _notation(self, color, piece, target, prev_col,
                  is_capture, promoted, castle_type):
        if castle_type:
            return castle_type

        ec      = self.enemy_color(color)
        check   = self.king_in_check(ec)
        sq      = NUM_TO_LETT[target[0]] + str(target[1] + 1)
        cap_sym = 'x' if is_capture else ''
        chk_sym = '+' if check else ''
        prev_f  = NUM_TO_LETT[prev_col]

        if promoted:
            # find what it promoted to
            new_piece = self.pieces(color)[self.locations(color).index(target)]
            p_sym = PIECE_NOTATION[PIECE_LIST.index(new_piece)]
            if is_capture:
                return f"{prev_f}x{sq}={p_sym}{chk_sym}"
            return f"{sq}={p_sym}{chk_sym}"

        if piece == 'pawn':
            if is_capture:
                return f"{prev_f}x{sq}{chk_sym}"
            return f"{sq}{chk_sym}"

        p_sym = PIECE_NOTATION[PIECE_LIST.index(piece)]
        return f"{p_sym}{cap_sym}{sq}{chk_sym}"

    # ── EVALUATION ─────────────────────────────────────────────────────────────
    def evaluate(self):
        score = 0
        for i, piece in enumerate(self.white_pieces):
            loc    = self.white_locations[i]
            score += PIECE_VALUES[piece] + WHITE_PST[piece][loc]
        for i, piece in enumerate(self.black_pieces):
            loc    = self.black_locations[i]
            score -= PIECE_VALUES[piece] + BLACK_PST[piece][loc]
        return score

    # ── AI ─────────────────────────────────────────────────────────────────────
    MAX_MOVES = 25   # cap branching factor

    def quiescence(self, alpha, beta, maximizing):
        """Search captures and checks until position is quiet."""
        if 'king' not in self.white_pieces:
            return -1000000
        if 'king' not in self.black_pieces:
            return 1000000

        stand_pat = self.evaluate()

        if maximizing:
            if stand_pat >= beta:
                return beta
            alpha = max(alpha, stand_pat)
        else:
            if stand_pat <= alpha:
                return alpha
            beta = min(beta, stand_pat)

        color   = 'white' if maximizing else 'black'
        e_color = self.enemy_color(color)
        e_locs  = set(self.locations(e_color))

        # only captures and checking moves
        raw = self.all_legal_moves_fast(color)
        noisy = []
        for pi, move in raw:
            if move in e_locs:
                noisy.append((pi, move))
            elif self._gives_check(pi, move, color):
                noisy.append((pi, move))

        # order captures by MVV-LVA
        noisy = self._order_moves(noisy, color)

        if maximizing:
            for pi, move in noisy:
                child = self.copy()
                child.make_move(pi, move, color, simulation=True)
                val = child.quiescence(alpha, beta, False)
                alpha = max(alpha, val)
                if beta <= alpha:
                    break
            return alpha
        else:
            for pi, move in noisy:
                child = self.copy()
                child.make_move(pi, move, color, simulation=True)
                val = child.quiescence(alpha, beta, True)
                beta = min(beta, val)
                if beta <= alpha:
                    break
            return beta

    def _gives_check(self, pi, move, color):
        """Statically detect if a move gives check without simulating the board."""
        my_piece = self.pieces(color)[pi]
        e_color  = self.enemy_color(color)
        e_pieces = self.pieces(e_color)
        e_locs   = self.locations(e_color)
        
        if 'king' not in e_pieces:
            return False
        king_pos = e_locs[e_pieces.index('king')]
        
        # temporarily place the piece on the target square
        # then check if it attacks the king from there
        dx = king_pos[0] - move[0]
        dy = king_pos[1] - move[1]
        adx, ady = abs(dx), abs(dy)
        
        all_locs = set(self.white_locations) | set(self.black_locations)
        all_locs.discard(self.locations(color)[pi])  # remove piece from old square
        # add it to new square (it may already be there if capture — handled by e_locs)
        
        def has_clear_line(from_sq, to_sq, step_x, step_y):
            x, y = from_sq[0] + step_x, from_sq[1] + step_y
            while (x, y) != to_sq:
                if (x, y) in all_locs:
                    return False
                x += step_x
                y += step_y
            return True
        
        # slider directions
        is_rook_move   = (dx == 0 or dy == 0)
        is_bishop_move = (adx == ady)
        
        if my_piece in ('rook', 'queen', 'amazon', 'chancellor'):
            if is_rook_move and dx != 0 or dy != 0:
                sx = 0 if dx == 0 else (1 if dx > 0 else -1)
                sy = 0 if dy == 0 else (1 if dy > 0 else -1)
                if is_rook_move and has_clear_line(move, king_pos, sx, sy):
                    return True

        if my_piece in ('bishop', 'queen', 'amazon', 'archbishop'):
            if is_bishop_move:
                sx = 1 if dx > 0 else -1
                sy = 1 if dy > 0 else -1
                if has_clear_line(move, king_pos, sx, sy):
                    return True

        if my_piece in ('knight', 'amazon', 'archbishop', 'chancellor'):
            if (adx == 1 and ady == 2) or (adx == 2 and ady == 1):
                return True

        if my_piece in ('camel',):
            if (adx == 1 and ady == 3) or (adx == 3 and ady == 1):
                return True

        if my_piece == 'general':
            if adx <= 1 and ady <= 1 and (adx + ady) > 0:
                return True

        if my_piece == 'king':
            if adx <= 1 and ady <= 1 and (adx + ady) > 0:
                return True

        return False

    def _order_moves(self, moves, color):
        e_locs     = self.locations(self.enemy_color(color))
        e_pieces   = self.pieces(self.enemy_color(color))
        e_locs_set = set(e_locs)
        pst        = WHITE_PST if color == 'white' else BLACK_PST

        def score(item):
            pi, move = item
            my_piece = self.pieces(color)[pi]
            cur_pos  = self.locations(color)[pi]

            if move in e_locs_set:
                victim = e_pieces[e_locs.index(move)]
                return 10000 + PIECE_VALUES[victim] - PIECE_VALUES[my_piece] // 10

            if self._gives_check(pi, move, color):
                return 5000

            pst_gain = pst[my_piece][move] - pst[my_piece][cur_pos]
            return pst_gain

        return sorted(moves, key=score, reverse=True)[:self.MAX_MOVES]

    def _order_moves_uncapped(self, moves, color):
        e_locs     = self.locations(self.enemy_color(color))
        e_pieces   = self.pieces(self.enemy_color(color))
        e_locs_set = set(e_locs)
        pst        = WHITE_PST if color == 'white' else BLACK_PST

        def score(item):
            pi, move = item
            my_piece = self.pieces(color)[pi]
            cur_pos  = self.locations(color)[pi]

            if move in e_locs_set:
                victim = e_pieces[e_locs.index(move)]
                return 10000 + PIECE_VALUES[victim] - PIECE_VALUES[my_piece] // 10

            if self._gives_check(pi, move, color):
                return 5000

            pst_gain = pst[my_piece][move] - pst[my_piece][cur_pos]
            return pst_gain

        return sorted(moves, key=score, reverse=True)  # no cap

    def minimax(self, depth, alpha, beta, maximizing):
        if 'king' not in self.white_pieces:
            return -1000000
        if 'king' not in self.black_pieces:
            return 1000000

        if depth == 0:
            return self.quiescence(alpha, beta, maximizing)

        color = 'white' if maximizing else 'black'

        if self.king_in_check(color):
            # in check: use full legal movegen and no MAX_MOVES cap
            # every legal move is either a block, capture, or king move — all critical
            raw     = self.all_legal_moves(color)
            ordered = self._order_moves_uncapped(raw, color)
        else:
            raw     = self.all_legal_moves_fast(color)
            ordered = self._order_moves(raw, color)

        if not ordered:
            if 'king' not in self.pieces(color):
                return -1000000 if maximizing else 1000000
            if self.king_in_check(color):
                return (-1000000 + (10 - depth)) if maximizing else (1000000 - (10 - depth))
            return 0  # stalemate

        if maximizing:
            best = -float('inf')
            for pi, move in ordered:
                child = self.copy()
                child.make_move(pi, move, 'white', simulation=True)
                val  = child.minimax(depth - 1, alpha, beta, False)
                best = max(best, val)
                alpha = max(alpha, val)
                if beta <= alpha:
                    break
            return best
        else:
            best = float('inf')
            for pi, move in ordered:
                child = self.copy()
                child.make_move(pi, move, 'black', simulation=True)
                val  = child.minimax(depth - 1, alpha, beta, True)
                best = min(best, val)
                beta = min(beta, val)
                if beta <= alpha:
                    break
            return best

    def best_move(self, color, depth=3):
        """Return (piece_index, move) for the best move at given depth."""
        maximizing = (color == 'white')
        best_score = -float('inf') if maximizing else float('inf')
        best       = None
        start = time.time()

        moves = self._order_moves_uncapped(self.all_legal_moves(color), color)

        for pi, move in moves:
            child = self.copy()
            notation = child.make_move(pi, move, color, simulation=True)
            score = child.minimax(depth - 1, -float('inf'), float('inf'), not maximizing)

            piece_name = self.pieces(color)[pi]
            sq = NUM_TO_LETT[move[0]] + str(move[1] + 1)
            print(f"MOVE: {piece_name} {sq}  SCORE: {score}")

            if maximizing and score > best_score:
                best_score = score
                best = (pi, move)
            elif not maximizing and score < best_score:
                best_score = score
                best = (pi, move)

        elapsed = time.time() - start
        print(f"Time: {elapsed:.2f}s. MOVE: {self.pieces(color)[best[0]]} {NUM_TO_LETT[best[1][0]] + str(best[1][1] + 1)}. Score: {best_score}")
        return best

    def random_move(self, color):
        """Return (piece_index, move) at random."""
        moves = self.all_legal_moves(color)
        if not moves:
            return None
        return random.choice(moves)
