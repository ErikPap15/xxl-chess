"""
constants.py -- shared game state, settings and assets.

Despite the name, this module holds both true constants (board size,
piece values, image paths) and the *mutable* game state that every other
module reads and writes (piece lists, whose turn it is, castling flags,
move caches...). Other files access it as `constants.<name>` so that they
all see the same, up-to-date values.

Board coordinates are (col, row) tuples with (0, 0) in the corner of
White's back rank. White starts on rows 0-1, Black on rows 12-13.
"""

# Importing Modules
import os
import pygame

pygame.init()

# ---------------- Fonts ----------------
font = pygame.font.Font('freesansbold.ttf', 20)
medium_font = pygame.font.Font('freesansbold.ttf', 40)
big_font = pygame.font.Font('freesansbold.ttf', 50)

# ---------------- Board & window geometry ----------------
BOARD_SIZE = 14          # 14x14 board
SQUARE_SIZE = 58     # size of one square
BOARD_PIXELS = BOARD_SIZE * SQUARE_SIZE
START_COL = 0

# Setting Width and height of the Chess Game screen
WIDTH = BOARD_PIXELS + 200   # extra side panel
HEIGHT = BOARD_PIXELS + 100  # bottom bar

# rows the pawns start on (pawns may move two squares from here)
WHITE_PAWN_START = 1
BLACK_PAWN_START = BOARD_SIZE - 2

PIECE_SIZE = SQUARE_SIZE - 0   # size of a piece image on the board
SMALL_SIZE = 30                # size of a captured-piece icon in the side panel

# Folder with the piece images. Built relative to this file, so the game
# works from any location / on any computer (previously a hard-coded
# Windows path).
_GAME_DIR = os.path.dirname(os.path.abspath(__file__))
PIECE_PATH = os.path.join(_GAME_DIR, '..', 'assets', 'pieces')

screen = pygame.display.set_mode([WIDTH, HEIGHT])

# promotion-menu state: [menu_open, pawn_index, color] (see main.py)
check_pawn_promot = [False, None, None]

# promoting = False
# promoting_pawn_index = None
# promoting_color = None

# ---------------- Piece images ----------------
# File names use the piece letter: P pawn, R rook, N knight, B bishop,
# Q queen, K king, A amazon, H archbishop, E chancellor, C camel, M general

def load_piece(path, size):
    """Load a PNG with transparency and scale it to `size` (w, h)."""
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.smoothscale(img, size)

white_pawn         = load_piece(f"{PIECE_PATH}/w_P.png", (PIECE_SIZE, PIECE_SIZE))
white_rook         = load_piece(f"{PIECE_PATH}/w_R.png", (PIECE_SIZE, PIECE_SIZE))
white_knight       = load_piece(f"{PIECE_PATH}/w_N.png", (PIECE_SIZE, PIECE_SIZE))
white_bishop       = load_piece(f"{PIECE_PATH}/w_B.png", (PIECE_SIZE, PIECE_SIZE))
white_queen        = load_piece(f"{PIECE_PATH}/w_Q.png", (PIECE_SIZE, PIECE_SIZE))
white_king         = load_piece(f"{PIECE_PATH}/w_K.png", (PIECE_SIZE, PIECE_SIZE))
white_amazon       = load_piece(f"{PIECE_PATH}/w_A.png", (PIECE_SIZE, PIECE_SIZE))
white_archbishop   = load_piece(f"{PIECE_PATH}/w_H.png", (PIECE_SIZE, PIECE_SIZE))
white_chancellor   = load_piece(f"{PIECE_PATH}/w_E.png", (PIECE_SIZE, PIECE_SIZE))
white_camel        = load_piece(f"{PIECE_PATH}/w_C.png", (PIECE_SIZE, PIECE_SIZE))
white_general      = load_piece(f"{PIECE_PATH}/w_M.png", (PIECE_SIZE, PIECE_SIZE))

black_pawn         = load_piece(f"{PIECE_PATH}/b_P.png", (PIECE_SIZE, PIECE_SIZE))
black_rook         = load_piece(f"{PIECE_PATH}/b_R.png", (PIECE_SIZE, PIECE_SIZE))
black_knight       = load_piece(f"{PIECE_PATH}/b_N.png", (PIECE_SIZE, PIECE_SIZE))
black_bishop       = load_piece(f"{PIECE_PATH}/b_B.png", (PIECE_SIZE, PIECE_SIZE))
black_queen        = load_piece(f"{PIECE_PATH}/b_Q.png", (PIECE_SIZE, PIECE_SIZE))
black_king         = load_piece(f"{PIECE_PATH}/b_K.png", (PIECE_SIZE, PIECE_SIZE))
black_amazon       = load_piece(f"{PIECE_PATH}/b_A.png", (PIECE_SIZE, PIECE_SIZE))
black_archbishop   = load_piece(f"{PIECE_PATH}/b_H.png", (PIECE_SIZE, PIECE_SIZE))
black_chancellor   = load_piece(f"{PIECE_PATH}/b_E.png", (PIECE_SIZE, PIECE_SIZE))
black_camel        = load_piece(f"{PIECE_PATH}/b_C.png", (PIECE_SIZE, PIECE_SIZE))
black_general      = load_piece(f"{PIECE_PATH}/b_M.png", (PIECE_SIZE, PIECE_SIZE))

# Image lists are in the SAME ORDER as `piece_list` below, so
# white_images[piece_list.index('rook')] is the white rook image.
white_images = [
    white_pawn, 
    white_queen, 
    white_king,
    white_knight, 
    white_rook, 
    white_bishop,
    white_amazon, 
    white_archbishop, 
    white_chancellor,
    white_camel,
    white_general, 
    ]

black_images = [
    black_pawn, 
    black_queen, 
    black_king,
    black_knight, 
    black_rook, 
    black_bishop,
    black_amazon, 
    black_archbishop, 
    black_chancellor,
    black_camel,
    black_general, 
    ]

# Smaller copies for the captured-pieces tray
small_white_images = [
    pygame.transform.smoothscale(img, (SMALL_SIZE, SMALL_SIZE))
    for img in white_images
]

small_black_images = [
    pygame.transform.smoothscale(img, (SMALL_SIZE, SMALL_SIZE))
    for img in black_images
]


# Every piece type, and its letter in move notation (same order)
piece_list = ['pawn', 'queen', 'king', 'knight', 'rook', 'bishop', 'amazon', 'archbishop', 'chancellor', 'camel', 'general']

piece_list_notation = ['', 'Q', 'K', 'N', 'R', 'B', 'A', 'H', 'E', 'C', 'M']

# Frame-rate control
timer = pygame.time.Clock()
fps = 60

# ---------------- Starting position ----------------
# Each side is two parallel lists: pieces[i] stands on locations[i].
# Back rank (col 0 -> 13), then a full row of 14 pawns.
# (Smaller test setup, handy for debugging castling:)
# white_pieces = ['rook', 'king', 'rook']
# white_locations = [(0, 0), (6, 0), (13, 0)]

# black_pieces = ['rook', 'king', 'rook']
# black_locations = [(0, 13),(6, 13), (13, 13)]

white_pieces = ['rook', 'knight', 'bishop', 'chancellor', 'camel', 'general', 'king', 'amazon', 'general', 'camel', 'archbishop', 'bishop', 'knight', 'rook',
                'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
white_locations = [(START_COL + i, 0) for i in range(BOARD_SIZE)] + \
                  [(START_COL + i, 1) for i in range(BOARD_SIZE)]

black_pieces = ['rook', 'knight', 'bishop', 'chancellor', 'camel', 'general', 'king', 'amazon', 'general', 'camel', 'archbishop', 'bishop', 'knight', 'rook',
                'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
black_locations = [(START_COL + i, 13) for i in range(BOARD_SIZE)] + \
                  [(START_COL + i, 12) for i in range(BOARD_SIZE)]

# pieces captured BY white / BY black (shown in the side panel)
captured_pieces_white = []
captured_pieces_black = []

# Folder containing nn_policy.py (the optional neural-net move-ordering
# hook). It lives next to this file; nn_policy.py itself finds model.py in
# ../training and the weights in ../models/checkpoint.pt. If torch or
# those files are missing, the bot silently falls back to its normal
# move ordering -- the network is not a hard dependency.
NN_BOT_DIR = _GAME_DIR

# lazy per-color move-options cache used by the fast search path
# (invalidated on every simulated move, computed on demand)
options_cache = {'white': None, 'black': None}
sq_index_cache = {'white': None, 'black': None}
# cache of squares attacked BY each color (keyed by attacker's color)
attacked_cache = {'white': None, 'black': None}

def invalidate_move_caches():
    """Clear every position-dependent cache above. Must be called any
    time the REAL board changes (a real move, a restored snapshot, or a
    game reset) -- not just inside the AI's simulated search -- since
    get_attacked_squares() (used by ordinary check_king()/check_options()
    calls, not just the AI) trusts these caches blindly and will
    otherwise keep returning a stale snapshot from whatever position was
    last computed, including a hypothetical position several moves deep
    inside the AI's search tree."""
    options_cache['white'] = None
    options_cache['black'] = None
    sq_index_cache['white'] = None
    sq_index_cache['black'] = None
    attacked_cache['white'] = None
    attacked_cache['black'] = None

# ---------------- Turn / selection state ----------------
# 0 - whites turn no selection: 1-whites turn piece selected: 2- black turn no selection, 3 - black turn piece selected
turn_step = 0
selection = 100      # index of the selected piece; 100 means 'nothing selected'
valid_moves = []     # legal destination squares of the selected piece

# check variables/ flashing counter
counter = 0
winner = ''
game_over = False

# column index -> file letter used in move notation (col 0 = 'n', col 13 = 'a')
num_to_lett = ['n','m','l','k','j','i','h','g','f','e','d','c','b','a']

# flags read by the notation printer for the move just played
capture_check = False   # was it a capture?  (adds 'x')
white_prom = False      # did a white pawn just promote?  (adds '=Q')
black_prom = False

# used for pawn-capture notation (e.g. 'exd5') -- only ever *set* by
# handle_piece_selection() (human clicks) and execute_random_move() (the
# random-move bot), never by get_minimax_move(). Initialized here so
# execute_move()'s notation printing doesn't crash with an AttributeError
# when the minimax AI is the first to move.
prev_pawn = ''

# ---------------- Castling rights ----------------
# A side may castle only if its king and the chosen rook have never moved
# ('left' = rook on column 0, 'right' = rook on column 13).
white_king_moved = False
black_king_moved = False

white_rook_moved = {'left': False, 'right': False}
black_rook_moved = {'left': False, 'right': False}

rotate_board = True   # False = white at bottom, True = black at bottom

# debug helpers: print all valid moves once per turn (currently disabled
# in logic.handle_piece_selection)
print_valid_moves_white = True
print_valid_moves_black = True

# AI control flags
white_is_ai = False
black_is_ai = True  # Start with black as AI

# ---------------- AI tuning ----------------
# Material value of each piece, in centipawns (pawn = 100). Used by the
# bot's evaluation and move ordering. The king's huge value makes losing
# it outweigh everything else.
PIECE_VALUES = {
    'pawn': 100,
    'knight': 300,
    'bishop': 400,
    'rook': 600,
    'queen': 1100,
    'king': 100000,

    'amazon': 1400,
    'archbishop': 800,
    'chancellor': 900,
    'general': 600,
    'camel': 350,
}

# Bonus per available move, per piece type (used by evaluate_mobility(),
# which the current evaluation no longer calls -- kept for experiments)
MOBILITY_WEIGHT = {
    'pawn': 0,
    'knight': 4,
    'bishop': 3,
    'rook': 2,
    'queen': 2,
    'king': 0,

    'amazon': 2,
    'archbishop':3,
    'chancellor': 3,
    'general': 4,
    'camel': 4,
}