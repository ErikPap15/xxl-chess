"""
logic.py -- the rules engine.

Knows what moves are LEGAL, never which move is best (that's bot.py).
Contents:
  - move generators for every piece type (check_<piece>)
  - attack maps, check / pin / checkmate detection
  - castling, pawn promotion, captures, executing a move
  - printing moves in algebraic notation, FEN export
  - resetting the game

Pieces on a 14x14 board:
  standard: pawn, knight, bishop, rook, queen, king
  fairy:    amazon     = queen + knight
            archbishop = bishop + knight
            chancellor = rook + knight
            general    = king (one step any direction) + knight
            camel      = (3,1) leaper, like a stretched knight

Move generators return PSEUDO-legal moves (they ignore whether the move
leaves your own king in check); remove_pinned_moves() filters those out.
"""

# Importing Modules
import pygame
from constants import *
import constants


# function to check all pieces valid options on board
def check_options(pieces, locations, turn, check_king_safety=True):
    """Pseudo-legal moves for every piece of one side.

    Returns a list parallel to `pieces`: element i is the list of squares
    piece i can move to. `check_king_safety=False` skips the (expensive)
    "is this square attacked?" test for king moves -- used when we only
    want to know which squares a side ATTACKS.
    """
    # O(1) occupancy sets, refreshed once per call instead of doing O(n)
    # list-membership scans inside every piece's move generation
    constants.white_loc_set = set(constants.white_locations)
    constants.black_loc_set = set(constants.black_locations)
    moves_list = []
    all_moves_list = []
    for i in range((len(pieces))):
        location = locations[i]
        piece = pieces[i]
        if piece == 'pawn':
            moves_list = check_pawn(location, turn)
        elif piece == 'rook':
            moves_list = check_rook(location, turn)
        elif piece == 'knight':
            moves_list = check_knight(location, turn)
        elif piece == 'bishop':
            moves_list = check_bishop(location, turn)
        elif piece == 'queen':
            moves_list = check_queen(location, turn)
        elif piece == 'king':
            moves_list = check_king(location, turn, check_king_safety)
        elif piece == 'amazon':
            moves_list = check_amazon(location, turn)
        elif piece == 'archbishop':
            moves_list = check_archbishop(location, turn)
        elif piece == 'chancellor':
            moves_list = check_chancellor(location, turn)
        elif piece == 'general':
            moves_list = check_general(location, turn)
        elif piece == 'camel':
            moves_list = check_camel(location, turn)    
        all_moves_list.append(moves_list)
    return all_moves_list


def square_is_attacked(square, enemy_pieces, enemy_locations, enemy_color):
    """True if any enemy piece can move to `square`. (Older, slower helper;
    get_attacked_squares() below is the cached replacement.)"""
    enemy_options = check_options(
        enemy_pieces,
        enemy_locations,
        enemy_color,
        check_king_safety=False 
    )

    for moves in enemy_options:
        if square in moves:
            return True
    return False


def get_attacked_squares(enemy_pieces, enemy_locations, enemy_color):
    """Compute the full set of squares attacked by one side, ONCE per
    position, cached by attacker color. Used instead of calling
    square_is_attacked() repeatedly (which used to recompute the entire
    enemy move list from scratch for every single candidate square)."""
    if constants.attacked_cache[enemy_color] is not None:
        return constants.attacked_cache[enemy_color]

    enemy_options = check_options(
        enemy_pieces,
        enemy_locations,
        enemy_color,
        check_king_safety=False
    )
    attacked = set()
    for moves in enemy_options:
        attacked.update(moves)
    constants.attacked_cache[enemy_color] = attacked
    return attacked

def check_king(position, color, check_king_safety=True):
    """King moves: one step in any direction, plus castling.

    Castling on this board moves the king 5 squares toward a rook that has
    never moved; every square in between must be empty and the king may
    not start in, pass through or land on an attacked square.
    With check_king_safety=False, attacked squares are not filtered and
    castling is skipped (used for attack maps and by the general).
    """
    moves_list = []

    if color == 'white':
        enemies_list = constants.black_locations
        friends_list = constants.white_locations
        friends_set = constants.white_loc_set
        enemies_set = constants.black_loc_set
        enemy_pieces = constants.black_pieces
        enemy_color = 'black'
        king_moved = constants.white_king_moved
        rook_moved = constants.white_rook_moved
        row = 0
    else:
        enemies_list = constants.white_locations
        friends_list = constants.black_locations
        friends_set = constants.black_loc_set
        enemies_set = constants.white_loc_set
        enemy_pieces = constants.white_pieces
        enemy_color = 'white'
        king_moved = constants.black_king_moved
        rook_moved = constants.black_rook_moved
        row = BOARD_SIZE - 1

    # compute enemy's attacked squares ONCE instead of per-candidate-square
    attacked = get_attacked_squares(enemy_pieces, enemies_list, enemy_color) if check_king_safety else None

    # normal king moves
    targets = [(1,0),(1,1),(1,-1),(-1,0),(-1,1),(-1,-1),(0,1),(0,-1)]

    for dx, dy in targets:
        target = (position[0] + dx, position[1] + dy)

        if not (0 <= target[0] < BOARD_SIZE and 0 <= target[1] < BOARD_SIZE):
            continue
        if target in friends_set:
            continue
        if check_king_safety:
            if target in attacked:
                continue
        moves_list.append(target)

    # ---------------- CASTLING ----------------
    if check_king_safety and not king_moved:
        # king must not be in check
        if position not in attacked:
            king_col = position[0]
            friends_pieces = constants.white_pieces if color == 'white' else constants.black_pieces
            friends_locations = constants.white_locations if color == 'white' else constants.black_locations

            # amazon-side castle: toward the higher-column (right) rook
            if not rook_moved['right']:
                rook_col = BOARD_SIZE - 1
                rook_sq = (rook_col, row)
                rook_present = (
                    rook_sq in friends_set and
                    friends_pieces[friends_locations.index(rook_sq)] == 'rook'
                )
                # EVERY square strictly between king and rook must be empty
                between = [(c, row) for c in range(king_col + 1, rook_col)]
                if rook_present and all(p not in friends_set and p not in enemies_set for p in between):
                    # king must not pass through or land on an attacked square
                    king_path = [(c, row) for c in range(king_col + 1, king_col + 6)]
                    if not any(p in attacked for p in king_path):
                        moves_list.append((king_col + 5, row))

            # king-side castle: toward the lower-column (left) rook
            if not rook_moved['left']:
                rook_col = 0
                rook_sq = (rook_col, row)
                rook_present = (
                    rook_sq in friends_set and
                    friends_pieces[friends_locations.index(rook_sq)] == 'rook'
                )
                between = [(c, row) for c in range(rook_col + 1, king_col)]
                if rook_present and all(p not in friends_set and p not in enemies_set for p in between):
                    king_path = [(c, row) for c in range(king_col - 5, king_col)]
                    if not any(p in attacked for p in king_path):
                        moves_list.append((king_col - 5, row))
    # ------------------------------------------

    return moves_list


# check queen valid moves
def check_queen(position, color):
    """Queen = bishop moves + rook moves."""
    moves_list = check_bishop(position, color)
    second_list = check_rook(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

# check bishop moves
def check_bishop(position, color):
    """Slide diagonally until blocked; an enemy square is included (capture),
    a friendly square is not."""
    moves_list = []
    friends_list = constants.white_loc_set if color == 'white' else constants.black_loc_set
    enemies_list = constants.black_loc_set if color == 'white' else constants.white_loc_set

    directions = [(1,1), (-1,1), (1,-1), (-1,-1)]

    for dx, dy in directions:
        chain = 1
        while True:
            next_pos = (position[0] + dx * chain, position[1] + dy * chain)

            if not (0 <= next_pos[0] < BOARD_SIZE and 0 <= next_pos[1] < BOARD_SIZE):
                break

            if next_pos in friends_list:
                break

            moves_list.append(next_pos)

            if next_pos in enemies_list:
                break

            chain += 1

    return moves_list


# check rook moves
def check_rook(position, color):
    """Slide horizontally/vertically until blocked (same rules as bishop)."""
    moves_list = []
    friends_list = constants.white_loc_set if color == 'white' else constants.black_loc_set
    enemies_list = constants.black_loc_set if color == 'white' else constants.white_loc_set

    directions = [(1,0), (-1,0), (0,1), (0,-1)]

    for dx, dy in directions:
        chain = 1
        while True:
            next_pos = (position[0] + dx * chain, position[1] + dy * chain)

            if not (0 <= next_pos[0] < BOARD_SIZE and 0 <= next_pos[1] < BOARD_SIZE):
                break

            if next_pos in friends_list:
                break

            moves_list.append(next_pos)

            if next_pos in enemies_list:
                break

            chain += 1

    return moves_list

# check valid pawn moves
def check_pawn(position, color):
    """Pawn: one step forward, two from the starting row, diagonal captures.
    White moves up (+1 row), Black moves down (-1 row). No en passant."""
    moves_list = []

    if color == 'white':
        direction = 1
        start_row = WHITE_PAWN_START
        enemies = constants.black_loc_set
        friends = constants.white_loc_set
    else:
        direction = -1
        start_row = BLACK_PAWN_START
        enemies = constants.white_loc_set
        friends = constants.black_loc_set

    # one square forward
    one_step = (position[0], position[1] + direction)
    if (one_step not in friends and
        one_step not in enemies and
        0 <= one_step[1] < BOARD_SIZE):
        moves_list.append(one_step)

        # two squares forward (first move)
        two_step = (position[0], position[1] + 2 * direction)
        if position[1] == start_row and two_step not in friends and two_step not in enemies:
            moves_list.append(two_step)

    # captures
    for dx in (-1, 1):
        capture = (position[0] + dx, position[1] + direction)
        if capture in enemies and 0 <= capture[0] < BOARD_SIZE and 0 <= capture[1] < BOARD_SIZE:
            moves_list.append(capture)

    return moves_list

def check_pawn_promotion():
    """Promote a pawn that has reached the promotion row to a queen.

    In this variant pawns promote in the MIDDLE of the board: White on
    row 7 (BOARD_SIZE - 7), Black on row 6 -- the bold line drawn across
    the board marks this boundary. Only one pawn can promote per move,
    so the function returns after the first one it finds.
    """
    # white pawns
    for i, piece in enumerate(constants.white_pieces):
        if piece == 'pawn' and constants.white_locations[i][1] == BOARD_SIZE - 7:
            constants.white_pieces[i] = 'queen'
            constants.white_prom = True
            return

    # black pawns
    for i, piece in enumerate(constants.black_pieces):
        if piece == 'pawn' and constants.black_locations[i][1] == 6:
            constants.black_pieces[i] = 'queen'
            constants.black_prom = True
            return


# check valid knight moves
def check_knight(position, color):
    moves_list = []
    if color == 'white':
        enemies_list = constants.black_loc_set
        friends_list = constants.white_loc_set
    else:
        friends_list = constants.black_loc_set
        enemies_list = constants.white_loc_set
    # 8 squares to check for knights, they can go two squares in one direction and one in another
    targets = [(1, 2), (1, -2), (2, 1), (2, -1),
               (-1, 2), (-1, -2), (-2, 1), (-2, -1)]
    for i in range(8):
        target = (position[0] + targets[i][0], position[1] + targets[i][1])
        if target not in friends_list and 0 <= target[0] < BOARD_SIZE and 0 <= target[1] < BOARD_SIZE:
            moves_list.append(target)
    return moves_list

def king_in_check(color, pieces, locations, enemy_pieces, enemy_locations):
    """True if `color`'s king is attacked in the given position."""
    options = check_options(enemy_pieces, enemy_locations, 'black' if color == 'white' else 'white')

    king_index = pieces.index('king')
    king_pos = locations[king_index]

    for moves in options:
        if king_pos in moves:
            return True
    return False

def check_amazon(position, color):
    """Amazon = bishop + rook + knight (queen + knight)."""
    moves_list = check_bishop(position, color)
    second_list = check_rook(position, color)
    third_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    for i in range(len(third_list)):
        moves_list.append(third_list[i])
    return moves_list

def check_archbishop(position, color):
    """Archbishop = bishop + knight."""
    moves_list = check_bishop(position, color)
    second_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

def check_chancellor(position, color):
    """Chancellor = rook + knight."""
    moves_list = check_rook(position, color)
    second_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

def check_general(position, color):
    """General = one king step in any direction + knight. Unlike the king it
    is not royal, so attacked squares are allowed and it cannot castle."""
    moves_list = check_king(position, color, check_king_safety=False)
    second_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

def check_camel(position, color):
    """Camel: leaps 3 squares one way and 1 the other (a 'long knight').
    Like the knight, it jumps over pieces."""
    moves_list = []
    if color == 'white':
        enemies_list = constants.black_loc_set
        friends_list = constants.white_loc_set
    else:
        friends_list = constants.black_loc_set
        enemies_list = constants.white_loc_set
    # 8 camel jumps: three squares in one direction and one in the other
    targets = [(1, 3), (1, -3), (3, 1), (3, -1),
               (-1, 3), (-1, -3), (-3, 1), (-3, -1)]
    for i in range(8):
        target = (position[0] + targets[i][0], position[1] + targets[i][1])
        if target not in friends_list and 0 <= target[0] < BOARD_SIZE and 0 <= target[1] < BOARD_SIZE:
            moves_list.append(target)
    return moves_list

def remove_pinned_moves(piece_index, moves, color, enemy_pieces=None, enemy_locations=None):
    """Filter pseudo-legal `moves` down to truly legal ones.

    Each move is tried on the real lists (including removing a captured
    piece), the king is tested for check, then the move is undone.
    Handles pins and "you must get out of check" in one place.
    """
    legal_moves = []

    # select correct lists
    if color == 'white':
        pieces = constants.white_pieces
        locations = constants.white_locations
        if enemy_pieces is None: enemy_pieces = constants.black_pieces
        if enemy_locations is None: enemy_locations = constants.black_locations
    else:
        pieces = constants.black_pieces
        locations = constants.black_locations
        if enemy_pieces is None: enemy_pieces = constants.white_pieces
        if enemy_locations is None: enemy_locations = constants.white_locations

    original_pos = locations[piece_index]

    for move in moves:
        # simulate move
        locations[piece_index] = move

        # simulate capture
        captured = None
        if move in enemy_locations:
            idx = enemy_locations.index(move)
            captured = (enemy_pieces[idx], enemy_locations[idx])
            enemy_pieces.pop(idx)
            enemy_locations.pop(idx)

        # check king safety
        if not king_in_check(color, pieces, locations, enemy_pieces, enemy_locations):
            legal_moves.append(move)

        # undo move
        locations[piece_index] = original_pos
        if captured:
            enemy_pieces.insert(idx, captured[0])
            enemy_locations.insert(idx, captured[1])

    return legal_moves


# check for valid moves for just selected piece
def check_valid_moves(selection, turn_step, white_options, black_options):
    """Legal moves of the currently selected piece (reads constants.selection
    and constants.turn_step; the arguments are kept for compatibility)."""
    if constants.selection == 100:
        return []

    if constants.turn_step < 2:
        options_list = constants.white_options
        color = 'white'
    else:
        options_list = constants.black_options
        color = 'black'

    if constants.selection < 0 or constants.selection >= len(options_list):
        return []

    raw_moves = options_list[constants.selection]
    return remove_pinned_moves(constants.selection, raw_moves, color)


def is_checkmate(color):
    """True if `color` is in check and has no legal move. (Stalemate -- no
    legal move while NOT in check -- is not detected here.)"""
    if color == 'white':
        pieces = constants.white_pieces
        locations = constants.white_locations
        enemy_pieces = constants.black_pieces
        enemy_locations = constants.black_locations
        options = check_options(pieces, locations, 'white')
    else:
        pieces = constants.black_pieces
        locations = constants.black_locations
        enemy_pieces = constants.white_pieces
        enemy_locations = constants.white_locations
        options = check_options(pieces, locations, 'black')

    # king must be in check
    if not king_in_check(color, pieces, locations, enemy_pieces, enemy_locations):
        return False

    # no legal moves available
    for i, moves in enumerate(options):
        legal_moves = remove_pinned_moves(i, moves, color)
        if legal_moves:
            return False

    return True

def reset_game():
    """Put every piece back on its starting square and clear all game state
    (called when ENTER is pressed after a game ends)."""

    # game state
    constants.game_over = False
    constants.winner = ''
    constants.invalidate_move_caches()

    # turn state (CRITICAL)
    constants.turn_step = 0          # WHITE always starts
    constants.selection = 100        # NOTHING selected
    constants.valid_moves.clear()

    # counters
    constants.counter = 0

    # promotion state
    constants.check_pawn_promot = [False, None, None]

    # game variables and images
    constants.white_pieces = ['rook', 'knight', 'bishop', 'chancellor', 'camel', 'general', 'king', 'amazon', 'general', 'camel', 'archbishop', 'bishop', 'knight', 'rook',
                    'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
    constants.white_locations = [(START_COL + i, 0) for i in range(BOARD_SIZE)] + \
                      [(START_COL + i, 1) for i in range(BOARD_SIZE)]
    constants.black_pieces = ['rook', 'knight', 'bishop', 'chancellor', 'camel', 'general', 'king', 'amazon', 'general', 'camel', 'archbishop', 'bishop', 'knight', 'rook',
                    'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
    constants.black_locations = [(START_COL + i, 13) for i in range(BOARD_SIZE)] + \
                      [(START_COL + i, 12) for i in range(BOARD_SIZE)]

    constants.captured_pieces_white = []
    constants.captured_pieces_black = []

    # recalc move options (IMPORTANT)
    constants.white_options = check_options(
        constants.white_pieces,
        constants.white_locations,
        'white'
    )
    constants.black_options = check_options(
        constants.black_pieces,
        constants.black_locations,
        'black'
    )

    constants.white_king_moved = False
    constants.black_king_moved = False
    constants.white_rook_moved = {'left': False, 'right': False}
    constants.black_rook_moved = {'left': False, 'right': False}



# ==================== MOVE NOTATION ====================
# Moves are printed to the console in algebraic-style notation, e.g.
#   Ce7     camel to e7          Qxh11+   queen captures on h11, check
#   g8=Q    pawn promotes        O-O      castling
# Files run n..a from column 0 to 13 (see constants.num_to_lett) and ranks
# 1..14. The flags constants.capture_check / white_prom / black_prom are
# set while the move is executed and cleared here after printing.

def white_notation(click_coords, prev_pawn, castle_type=None):
    """Print White's last move. click_coords is the destination square."""
    if castle_type:
        print(castle_type)
        return

    bking_in_check = king_in_check('black', constants.black_pieces, constants.black_locations, constants.white_pieces, constants.white_locations)

    if 'pawn' not in constants.white_pieces[constants.white_locations.index(click_coords)] and not constants.white_prom:

        if not constants.capture_check and not bking_in_check:
            print(piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+num_to_lett[click_coords[0]]+str(click_coords[1]+1)) 

        elif constants.capture_check and not bking_in_check:
            print(piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1))

        elif not constants.capture_check and bking_in_check:
            print(piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

        elif constants.capture_check and bking_in_check:
            print(piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

    else:

        if not constants.capture_check and not bking_in_check and not constants.white_prom:
            print(num_to_lett[click_coords[0]]+str(click_coords[1]+1)) 

        elif constants.capture_check and not bking_in_check and not constants.white_prom:
            print(constants.prev_pawn + piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1))

        elif not constants.capture_check and bking_in_check and not constants.white_prom:
            print(piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

        elif constants.capture_check and bking_in_check and not constants.white_prom:
            print(constants.prev_pawn + piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

        elif not constants.capture_check and not bking_in_check and constants.white_prom:
            print(num_to_lett[click_coords[0]]+str(click_coords[1]+1) + '=' +piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]) 

        elif constants.capture_check and not bking_in_check and constants.white_prom:
            print(constants.prev_pawn+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '=' +piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])])

        elif not constants.capture_check and bking_in_check and constants.white_prom:
            print(num_to_lett[click_coords[0]]+str(click_coords[1]+1) + '=' +piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+ '+' )

        elif constants.capture_check and bking_in_check and constants.white_prom:
            print(constants.prev_pawn+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '=' +piece_list_notation[piece_list.index(constants.white_pieces[constants.white_locations.index(click_coords)])]+ '+' )
    
    constants.capture_check = False
    constants.white_prom = False

def black_notation(click_coords, prev_pawn, castle_type=None):
    """Print Black's last move (mirror of white_notation)."""
    wking_in_check = king_in_check('white', constants.white_pieces, constants.white_locations, constants.black_pieces, constants.black_locations)

    if castle_type:
        print(castle_type)
        return

    if 'pawn' not in constants.black_pieces[constants.black_locations.index(click_coords)] and not constants.black_prom:

        if not constants.capture_check and not wking_in_check:
            print(piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+num_to_lett[click_coords[0]]+str(click_coords[1]+1)) 

        elif constants.capture_check and not wking_in_check:
            print(piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1))

        elif not constants.capture_check and wking_in_check:
            print(piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

        elif constants.capture_check and wking_in_check:
            print(piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

    else:

        if not constants.capture_check and not wking_in_check and not constants.black_prom:
            print(num_to_lett[click_coords[0]]+str(click_coords[1]+1)) 

        elif constants.capture_check and not wking_in_check and not constants.black_prom:
            print(constants.prev_pawn + piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1))

        elif not constants.capture_check and wking_in_check and not constants.black_prom:
            print(piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

        elif constants.capture_check and wking_in_check and not constants.black_prom:
            print(constants.prev_pawn + piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '+' )

        elif not constants.capture_check and not wking_in_check and constants.black_prom:
            print(num_to_lett[click_coords[0]]+str(click_coords[1]+1) + '=' +piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]) 

        elif constants.capture_check and not wking_in_check and constants.black_prom:
            print(constants.prev_pawn+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '=' +piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])])

        elif not constants.capture_check and wking_in_check and constants.black_prom:
            print(num_to_lett[click_coords[0]]+str(click_coords[1]+1) + '=' +piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+ '+' )

        elif constants.capture_check and wking_in_check and constants.black_prom:
            print(constants.prev_pawn+ 'x' +num_to_lett[click_coords[0]]+str(click_coords[1]+1)+ '=' +piece_list_notation[piece_list.index(constants.black_pieces[constants.black_locations.index(click_coords)])]+ '+' )
    
    constants.capture_check = False
    constants.black_prom = False   


# ==================== FEN GENERATION ====================

def generate_fen_direct(color_to_move='white'):
    """
    Generate FEN directly from constants (more efficient than parsing text).

    FEN is the standard one-line text description of a chess position,
    adapted here to 14 files. Uppercase = White, lowercase = Black.
    Castling rights use 'A'/'a' for the rook on the amazon side and
    'N'/'n' for the other. En passant is always '-' (not implemented).
    """
    
    piece_to_fen = {
        'pawn': 'P',
        'knight': 'N',
        'bishop': 'B',
        'rook': 'R',
        'queen': 'Q',
        'king': 'K',
        'amazon': 'A',
        'archbishop': 'H',
        'chancellor': 'E',
        'general': 'M',
        'camel': 'C'
    }
    
    # Create empty board
    board = [['' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

    # Place white pieces
    for i, loc in enumerate(constants.white_locations):
        piece = constants.white_pieces[i]
        row = loc[1]
        col = loc[0]
        board[row][BOARD_SIZE - 1 - col] = piece_to_fen[piece].upper()

    # Place black pieces
    for i, loc in enumerate(constants.black_locations):
        piece = constants.black_pieces[i]
        row = loc[1]
        col = loc[0]
        board[row][BOARD_SIZE - 1 - col] = piece_to_fen[piece].lower()
    
    # Build FEN string (from top rank to bottom rank)
    fen_rows = []
    for row in range(BOARD_SIZE - 1, -1, -1):
        fen_row = ''
        empty_count = 0
        
        for col in range(BOARD_SIZE):
            piece = board[row][col]
            
            if piece == '':
                empty_count += 1
            else:
                if empty_count > 0:
                    fen_row += str(empty_count)
                    empty_count = 0
                fen_row += piece
        
        if empty_count > 0:
            fen_row += str(empty_count)
        
        fen_rows.append(fen_row)
    
    piece_placement = '/'.join(fen_rows)
    active_color = 'w' if color_to_move == 'white' else 'b'
    
    # Castling rights
    castling = ''
    if not constants.white_king_moved:
        if not constants.white_rook_moved['right']:
            castling += 'A'
        if not constants.white_rook_moved['left']:
            castling += 'N'
    if not constants.black_king_moved:
        if not constants.black_rook_moved['right']:
            castling += 'a'
        if not constants.black_rook_moved['left']:
            castling += 'n'
    
    castling = castling if castling else '-'
    
    fen = f"{piece_placement} {active_color} {castling} - 0 {str((constants.counter) + 1)}"
    
    return fen

# ==================== HUMAN MOVE HANDLING ====================

def handle_piece_selection(click_coords, color):
    """Handle selecting a piece to move"""
    if color == 'white':
        if click_coords in constants.white_locations:
            if constants.print_valid_moves_white:
                # print(get_all_valid_moves('white'))
                constants.print_valid_moves_white = False
            
            constants.selection = constants.white_locations.index(click_coords)
            constants.prev_pawn = num_to_lett[click_coords[0]]
            
            if constants.turn_step == 0:
                constants.turn_step = 1
            return True
    else:  # black
        if click_coords in constants.black_locations:
            if constants.print_valid_moves_black:
                # print(get_all_valid_moves('black'))
                constants.print_valid_moves_black = False
            
            constants.selection = constants.black_locations.index(click_coords)
            constants.prev_pawn = num_to_lett[click_coords[0]]
            
            if constants.turn_step == 2:
                constants.turn_step = 3
            return True
    return False


def get_castle_type(piece, click_coords, old_x):
    """Determine if move is a castle and what type (a king moving exactly
    5 squares sideways is always a castle)."""
    if piece == 'king' and abs(click_coords[0] - old_x) == 5:
        if click_coords[0] > old_x:
            return 'O-O-O'  # kingside
        else:
            return 'O-O'  # queenside
    return None


def handle_castling(piece, click_coords, old_x, old_y, locations):
    """Move the rook during castling: it jumps to the square next to the
    king, on the side the king came from."""
    if piece == 'king' and abs(click_coords[0] - old_x) == 5:
        if click_coords[0] > old_x:  # amazon-side
            rook_from = (BOARD_SIZE - 1, old_y)
            rook_to = (old_x + 4, old_y)
        else:  # king-side
            rook_from = (0, old_y)
            rook_to = (old_x - 4, old_y)
        
        rook_index = locations.index(rook_from)
        locations[rook_index] = rook_to


def track_piece_movement(piece, old_x, color):
    """Track king and rook movements for castling rights (once a king or a
    corner rook moves, that castling option is gone for good)."""
    if color == 'white':
        if piece == 'king':
            constants.white_king_moved = True
        elif piece == 'rook':
            if old_x == 0:
                constants.white_rook_moved['left'] = True
            elif old_x == BOARD_SIZE - 1:
                constants.white_rook_moved['right'] = True
    else:  # black
        if piece == 'king':
            constants.black_king_moved = True
        elif piece == 'rook':
            if old_x == 0:
                constants.black_rook_moved['left'] = True
            elif old_x == BOARD_SIZE - 1:
                constants.black_rook_moved['right'] = True


def handle_capture(click_coords, color):
    """Handle capturing opponent's piece: remove it from the board, add it
    to the captured tray, and cancel castling if a corner rook was taken."""
    if color == 'white':
        if click_coords in constants.black_locations:
            constants.capture_check = True
            black_piece = constants.black_locations.index(click_coords)
            captured_piece = constants.black_pieces[black_piece]
            
            # Track if a rook was captured
            if captured_piece == 'rook':
                captured_x = constants.black_locations[black_piece][0]
                if captured_x == 0:
                    constants.black_rook_moved['left'] = True
                elif captured_x == BOARD_SIZE - 1:
                    constants.black_rook_moved['right'] = True
            
            constants.captured_pieces_white.append(captured_piece)
            constants.black_pieces.pop(black_piece)
            constants.black_locations.pop(black_piece)
    else:  # black
        if click_coords in constants.white_locations:
            constants.capture_check = True
            white_piece = constants.white_locations.index(click_coords)
            captured_piece = constants.white_pieces[white_piece]
            
            # Track if a rook was captured
            if captured_piece == 'rook':
                captured_x = constants.white_locations[white_piece][0]
                if captured_x == 0:
                    constants.white_rook_moved['left'] = True
                elif captured_x == BOARD_SIZE - 1:
                    constants.white_rook_moved['right'] = True
            
            constants.captured_pieces_black.append(captured_piece)
            constants.white_pieces.pop(white_piece)
            constants.white_locations.pop(white_piece)


def execute_move(click_coords, color, move_number):
    """Execute a complete move for the given color.

    The piece to move is constants.selection; click_coords is where it
    goes. Order of work: castling rook move -> castling-rights update ->
    move the piece -> capture -> refresh move lists -> promotion -> hand
    the turn over -> checkmate test -> print notation.
    """
    if color == 'white':
        constants.print_valid_moves_white = True
        
        old_x, old_y = constants.white_locations[constants.selection]
        piece = constants.white_pieces[constants.selection]
        locations = constants.white_locations
        
        castle_type = get_castle_type(piece, click_coords, old_x)
        handle_castling(piece, click_coords, old_x, old_y, locations)
        track_piece_movement(piece, old_x, 'white')
        
        constants.white_locations[constants.selection] = click_coords
        handle_capture(click_coords, 'white')
        constants.invalidate_move_caches()
        
        # Update options
        constants.black_options = check_options(
            constants.black_pieces, constants.black_locations, 'black')
        constants.white_options = check_options(
            constants.white_pieces, constants.white_locations, 'white')
        
        check_pawn_promotion()
        constants.turn_step = 2
        constants.selection = 100
        constants.valid_moves = []
        
        if is_checkmate('black'):
            constants.winner = 'white'
            constants.game_over = True
        
        print(str(move_number) + '.')
        white_notation(click_coords, constants.prev_pawn, castle_type)
        
    else:  # black
        constants.print_valid_moves_black = True
        
        old_x, old_y = constants.black_locations[constants.selection]
        piece = constants.black_pieces[constants.selection]
        locations = constants.black_locations
        
        castle_type = get_castle_type(piece, click_coords, old_x)
        handle_castling(piece, click_coords, old_x, old_y, locations)
        track_piece_movement(piece, old_x, 'black')
        
        constants.black_locations[constants.selection] = click_coords
        handle_capture(click_coords, 'black')
        constants.invalidate_move_caches()
        
        # Update options
        constants.black_options = check_options(
            constants.black_pieces, constants.black_locations, 'black')
        constants.white_options = check_options(
            constants.white_pieces, constants.white_locations, 'white')
        
        check_pawn_promotion()
        constants.turn_step = 0
        constants.selection = 100
        constants.valid_moves = []
        
        if is_checkmate('white'):
            constants.winner = 'black'
            constants.game_over = True
        
        black_notation(click_coords, constants.prev_pawn, castle_type)
        print('')
