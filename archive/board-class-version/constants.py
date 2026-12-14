# constants.py — display constants, images, fonts only.
# Game state now lives in Board (board.py).

import pygame
pygame.init()

# ── DISPLAY ────────────────────────────────────────────────────────────────────
BOARD_SIZE   = 14
SQUARE_SIZE  = 58
BOARD_PIXELS = BOARD_SIZE * SQUARE_SIZE
WIDTH        = BOARD_PIXELS + 200
HEIGHT       = BOARD_PIXELS + 100

# ── FONTS ──────────────────────────────────────────────────────────────────────
font        = pygame.font.Font('freesansbold.ttf', 20)
medium_font = pygame.font.Font('freesansbold.ttf', 40)
big_font    = pygame.font.Font('freesansbold.ttf', 50)

screen = pygame.display.set_mode([WIDTH, HEIGHT])
timer  = pygame.time.Clock()
fps    = 60

# ── PIECE IMAGES ───────────────────────────────────────────────────────────────
PIECE_SIZE = SQUARE_SIZE
SMALL_SIZE = 30
PIECE_PATH = r"C:\Users\paper\OneDrive\Υπολογιστής\Chess with Python\Chess_pieces"

def _load(name, size):
    img = pygame.image.load(f"{PIECE_PATH}/{name}.png").convert_alpha()
    return pygame.transform.smoothscale(img, size)

SZ  = (PIECE_SIZE, PIECE_SIZE)
SSZ = (SMALL_SIZE, SMALL_SIZE)

WHITE_IMAGES = {
    'pawn':       _load('w_P', SZ),
    'rook':       _load('w_R', SZ),
    'knight':     _load('w_N', SZ),
    'bishop':     _load('w_B', SZ),
    'queen':      _load('w_Q', SZ),
    'king':       _load('w_K', SZ),
    'amazon':     _load('w_A', SZ),
    'archbishop': _load('w_H', SZ),
    'chancellor': _load('w_E', SZ),
    'camel':      _load('w_C', SZ),
    'general':    _load('w_M', SZ),
}

BLACK_IMAGES = {
    'pawn':       _load('b_P', SZ),
    'rook':       _load('b_R', SZ),
    'knight':     _load('b_N', SZ),
    'bishop':     _load('b_B', SZ),
    'queen':      _load('b_Q', SZ),
    'king':       _load('b_K', SZ),
    'amazon':     _load('b_A', SZ),
    'archbishop': _load('b_H', SZ),
    'chancellor': _load('b_E', SZ),
    'camel':      _load('b_C', SZ),
    'general':    _load('b_M', SZ),
}

SMALL_WHITE = {k: pygame.transform.smoothscale(v, SSZ) for k, v in WHITE_IMAGES.items()}
SMALL_BLACK = {k: pygame.transform.smoothscale(v, SSZ) for k, v in BLACK_IMAGES.items()}
