# Importing Modules
import pygame
from constants import *
import constants
import random
import copy
import math
import time

# function to check all pieces valid options on board
def check_options(pieces, locations, turn, check_king_safety=True):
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
    moves_list = check_bishop(position, color)
    second_list = check_rook(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

# check bishop moves
def check_bishop(position, color):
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
    options = check_options(enemy_pieces, enemy_locations, 'black' if color == 'white' else 'white')

    king_index = pieces.index('king')
    king_pos = locations[king_index]

    for moves in options:
        if king_pos in moves:
            return True
    return False

def check_amazon(position, color):
    moves_list = check_bishop(position, color)
    second_list = check_rook(position, color)
    third_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    for i in range(len(third_list)):
        moves_list.append(third_list[i])
    return moves_list

def check_archbishop(position, color):
    moves_list = check_bishop(position, color)
    second_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

def check_chancellor(position, color):
    moves_list = check_rook(position, color)
    second_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

def check_general(position, color):
    moves_list = check_king(position, color, check_king_safety=False)
    second_list = check_knight(position, color)
    for i in range(len(second_list)):
        moves_list.append(second_list[i])
    return moves_list

def check_camel(position, color):
    moves_list = []
    if color == 'white':
        enemies_list = constants.black_loc_set
        friends_list = constants.white_loc_set
    else:
        friends_list = constants.black_loc_set
        enemies_list = constants.white_loc_set
    # 8 squares to check for knights, they can go two squares in one direction and one in another
    targets = [(1, 3), (1, -3), (3, 1), (3, -1),
               (-1, 3), (-1, -3), (-3, 1), (-3, -1)]
    for i in range(8):
        target = (position[0] + targets[i][0], position[1] + targets[i][1])
        if target not in friends_list and 0 <= target[0] < BOARD_SIZE and 0 <= target[1] < BOARD_SIZE:
            moves_list.append(target)
    return moves_list

def remove_pinned_moves(piece_index, moves, color, enemy_pieces=None, enemy_locations=None):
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

    # game state
    constants.game_over = False
    constants.winner = ''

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



def white_notation(click_coords, prev_pawn, castle_type=None):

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

# def get_all_valid_moves(color):
#     """
#     Calculate all valid moves for all pieces of the given color.
#     Returns a list of tuples: (piece_index, list_of_valid_moves)
#     """
#     all_valid_moves = []
#     legal_moves_mod = []
    
#     if color == 'white':
#         pieces = constants.white_pieces
#         locations = constants.white_locations
#         options_list = constants.white_options
#     else:
#         pieces = constants.black_pieces
#         locations = constants.black_locations
#         options_list = constants.black_options
    
#     for i in range(len(pieces)):
#         raw_moves = options_list[i]
#         legal_moves = remove_pinned_moves(i, raw_moves, color)

#         if legal_moves:
#             for j in legal_moves:
#                 legal_moves_mod.append((num_to_lett[j[0]],j[1]+1))

#         if legal_moves:  # Only add if there are valid moves
#             all_valid_moves.append((pieces[i], legal_moves_mod))

#         legal_moves_mod = [] 

#     return all_valid_moves

def get_all_valid_moves(color):
    """
    Calculate all valid moves for all pieces of the given color.
    Returns a list of tuples: (piece_index, list_of_valid_moves)
    """
    all_valid_moves = []
    legal_moves_mod = []
    
    if color == 'white':
        pieces = constants.white_pieces
        locations = constants.white_locations
        options_list = constants.white_options
    else:
        pieces = constants.black_pieces
        locations = constants.black_locations
        options_list = constants.black_options
    
    for i in range(len(pieces)):
        raw_moves = options_list[i]
        legal_moves = remove_pinned_moves(i, raw_moves, color)

        if legal_moves:  # Only add if there are valid moves
            all_valid_moves.append((i, legal_moves))

    return all_valid_moves

def generate_fen_direct(color_to_move='white'):
    """
    Generate FEN directly from constants (more efficient than parsing text).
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

# ==================== RANDOM MOVE BOT ====================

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
    """Determine if move is a castle and what type"""
    if piece == 'king' and abs(click_coords[0] - old_x) == 5:
        if click_coords[0] > old_x:
            return 'O-O-O'  # kingside
        else:
            return 'O-O'  # queenside
    return None


def handle_castling(piece, click_coords, old_x, old_y, locations):
    """Move the rook during castling"""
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
    """Track king and rook movements for castling rights"""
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
    """Handle capturing opponent's piece"""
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
    """Execute a complete move for the given color"""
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

def execute_move_sim(click_coords, color, move_number):
    """Execute a complete move for the given color"""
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
        
def execute_random_move(color):
    """Execute a random valid move for the given color"""
    all_moves = get_all_valid_moves(color)
    
    if not all_moves:
        return False  # No valid moves available
    
    # Pick a random piece that has valid moves
    piece_index, valid_moves = random.choice(all_moves)
    
    # DEBUG: Print what we got
    # print(f"DEBUG: piece_index = {piece_index}, type = {type(piece_index)}")
    
    # Pick a random move for that piece
    random_move = random.choice(valid_moves)
    
    # Set the selection to this piece
    constants.selection = piece_index
    
    if color == 'white':
        col_index = constants.white_locations[piece_index][0]
        constants.prev_pawn = num_to_lett[col_index]
    else:
        col_index = constants.black_locations[piece_index][0]
        constants.prev_pawn = num_to_lett[col_index]
    
    return random_move

# ==================== SMART BOT ====================

def evaluate_material():
    score = 0

    for p in constants.white_pieces:
        score += PIECE_VALUES[p]

    for p in constants.black_pieces:
        score -= PIECE_VALUES[p]

    return score

def evaluate_mobility():
    score = 0

    for idx, moves in enumerate(constants.white_options):
        piece = constants.white_pieces[idx]
        weight = MOBILITY_WEIGHT.get(piece, 0)
        score += weight * len(moves)

    for idx, moves in enumerate(constants.black_options):
        piece = constants.black_pieces[idx]
        weight = MOBILITY_WEIGHT.get(piece, 0)
        score -= weight * len(moves)

    return score

# def evaluate():
#     return (
#         evaluate_material()
#         + evaluate_mobility()
#     )


def save_game_state():
    return {
        "white_pieces": constants.white_pieces[:],
        "black_pieces": constants.black_pieces[:],
        "white_locations": constants.white_locations[:],
        "black_locations": constants.black_locations[:],
        "captured_pieces_white": constants.captured_pieces_white[:],
        "captured_pieces_black": constants.captured_pieces_black[:],
        "turn_step": constants.turn_step,
        "game_over": constants.game_over,
        "winner": constants.winner,
        "capture_check": constants.capture_check,
        "white_prom": constants.white_prom,
        "black_prom": constants.black_prom
    }

def restore_game_state(state):
    constants.white_pieces = state["white_pieces"]
    constants.black_pieces = state["black_pieces"]
    constants.white_locations = state["white_locations"]
    constants.black_locations = state["black_locations"]
    constants.captured_pieces_white = state["captured_pieces_white"]
    constants.captured_pieces_black = state["captured_pieces_black"]
    constants.turn_step = state["turn_step"]
    constants.game_over = state["game_over"]
    constants.winner = state["winner"]
    constants.capture_check = state["capture_check"]
    constants.white_prom = state["white_prom"]
    constants.black_prom = state["black_prom"]

def execute_move_sim_fast(piece_index, move, color):
    if color == 'white':
        locations, pieces = constants.white_locations, constants.white_pieces
        e_locations, e_pieces = constants.black_locations, constants.black_pieces
    else:
        locations, pieces = constants.black_locations, constants.black_pieces
        e_locations, e_pieces = constants.white_locations, constants.white_pieces

    # O(1) capture lookup via the cached square->index dict, instead of
    # e_locations.index(move) which linearly scans the enemy piece list
    enemy_color = 'black' if color == 'white' else 'white'
    enemy_idx_map = get_cached_sq_index(enemy_color)
    if move in enemy_idx_map:
        idx = enemy_idx_map[move]
        e_locations.pop(idx)
        e_pieces.pop(idx)

    # move
    old_x = locations[piece_index][0]
    is_castle = pieces[piece_index] == 'king' and abs(move[0] - old_x) == 5
    locations[piece_index] = move

    if is_castle:
        row = move[1]
        if move[0] > old_x:  # amazon-side: rook comes from the far (high-column) corner
            rook_from = (BOARD_SIZE - 1, row)
            rook_to = (old_x + 4, row)
        else:  # king-side: rook comes from the near (col 0) corner
            rook_from = (0, row)
            rook_to = (old_x - 4, row)
        if rook_from in locations:
            locations[locations.index(rook_from)] = rook_to


    # auto-promote to queen during search
    if pieces[piece_index] == 'pawn':
        if color == 'white' and move[1] == BOARD_SIZE - 7:
            pieces[piece_index] = 'queen'
        elif color == 'black' and move[1] == 6:
            pieces[piece_index] = 'queen'

    # invalidate cached options and square-index maps — they'll be
    # recomputed lazily, only for whichever side actually needs them next
    # (evaluate() doesn't use them at all, and each search node only asks
    # for ONE side's moves)
    constants.options_cache['white'] = None
    constants.options_cache['black'] = None
    constants.sq_index_cache['white'] = None
    constants.sq_index_cache['black'] = None
    constants.attacked_cache['white'] = None
    constants.attacked_cache['black'] = None

def get_cached_options(color):
    """Lazily compute + memoize check_options() for one side, valid until
    the next move is made (execute_move_sim_fast invalidates the cache)."""
    if constants.options_cache[color] is None:
        if color == 'white':
            constants.options_cache['white'] = check_options(
                constants.white_pieces, constants.white_locations, 'white')
        else:
            constants.options_cache['black'] = check_options(
                constants.black_pieces, constants.black_locations, 'black')
    return constants.options_cache[color]

def get_cached_sq_index(color):
    """Lazily compute + memoize a {square: piece_index} dict for one side,
    valid until the next move is made. Gives O(1) 'what piece (if any) is
    on this square' lookups instead of list.index() O(n) scans."""
    if constants.sq_index_cache[color] is None:
        locations = constants.white_locations if color == 'white' else constants.black_locations
        constants.sq_index_cache[color] = {loc: i for i, loc in enumerate(locations)}
    return constants.sq_index_cache[color]

def get_all_valid_moves_fast(color):
    """Pseudo-legal moves for use inside minimax, EXCEPT: when this side's
    king is currently in check, moves are filtered down to ones that
    actually escape it (via remove_pinned_moves). This is what lets the
    search recognize forced mates and required defenses instead of
    treating any pseudo-legal shuffle as an equally valid response to
    being in check.

    (Pins that don't currently put the king in check — e.g. moving a
    piece that WOULD expose the king next move, while not in check right
    now — are still not filtered here, to avoid paying the expensive
    simulate-every-move cost at every single node. That's a separate,
    rarer gap than the one this fixes.)
    """
    options_list = get_cached_options(color)
    raw = [(i, moves) for i, moves in enumerate(options_list) if moves]

    pieces = constants.white_pieces if color == 'white' else constants.black_pieces
    locations = constants.white_locations if color == 'white' else constants.black_locations
    if 'king' not in pieces:
        return raw

    king_idx = pieces.index('king')
    king_pos = locations[king_idx]

    enemy_color = 'black' if color == 'white' else 'white'
    enemy_pieces = constants.black_pieces if color == 'white' else constants.white_pieces
    enemy_locations = constants.black_locations if color == 'white' else constants.white_locations

    # this attacked-squares set is a free byproduct of get_cached_options()
    # above (computed while generating the king's own moves), so this is
    # just a cheap lookup, not a fresh recompute
    attacked = get_attacked_squares(enemy_pieces, enemy_locations, enemy_color)

    if king_pos not in attacked:
        return raw  # not in check — fast pseudo-legal path, unaffected

    # in check: verify each candidate actually gets the king out of it
    filtered = []
    for piece_index, moves in raw:
        legal = remove_pinned_moves(piece_index, moves, color, enemy_pieces, enemy_locations)
        if legal:
            filtered.append((piece_index, legal))
    return filtered

def make_move(piece_index, target, color):
    if color == 'white':
        locations = constants.white_locations
        pieces = constants.white_pieces
        enemy_locations = constants.black_locations
        enemy_pieces = constants.black_pieces
    else:
        locations = constants.black_locations
        pieces = constants.black_pieces
        enemy_locations = constants.white_locations
        enemy_pieces = constants.white_pieces

    # capture
    if target in enemy_locations:
        idx = enemy_locations.index(target)
        enemy_locations.pop(idx)
        enemy_pieces.pop(idx)

    # move piece
    locations[piece_index] = target

def score_move_for_ordering(move, color):
    """Higher = search first"""
    enemy_color = "black" if color == "white" else "white"
    enemy_pieces = constants.black_pieces if color == "white" else constants.white_pieces
    enemy_idx_map = get_cached_sq_index(enemy_color)
    if move in enemy_idx_map:
        idx = enemy_idx_map[move]
        return PIECE_VALUES[enemy_pieces[idx]]  # captures ordered by piece value
    return 0

def minimax(depth, alpha, beta, maximizing):

    MAX_MOVES_PER_NODE = 1000

    if depth == 0:
        return evaluate()

    if maximizing:
        raw = [(pi, m) for pi, moves in get_all_valid_moves_fast("white") for m in moves]
        all_moves = sorted(raw, key=lambda x: score_move_for_ordering(x[1], "white"), reverse=True)[:MAX_MOVES_PER_NODE]
        
        # terminal node check
        if not all_moves:
            # white has no moves — check if it's checkmate or stalemate
            if king_in_check('white', constants.white_pieces, constants.white_locations,
                             constants.black_pieces, constants.black_locations):
                return -1000000 + (10 - depth)  # checkmate, sooner is worse
            return 0  # stalemate

        max_eval = -float("inf")
        for piece_index, move in all_moves:
            snapshot = save_game_state()
            execute_move_sim_fast(piece_index, move, "white")
            eval = minimax(depth - 1, alpha, beta, False)
            restore_game_state(snapshot)
            if eval > max_eval:
                max_eval = eval
            if eval > alpha:
                alpha = eval
            if beta <= alpha:
                break
        return max_eval

    else:
        raw = [(pi, m) for pi, moves in get_all_valid_moves_fast("black") for m in moves]
        all_moves = sorted(raw, key=lambda x: score_move_for_ordering(x[1], "black"), reverse=True)[:MAX_MOVES_PER_NODE]
        
        # terminal node check
        if not all_moves:
            if king_in_check('black', constants.black_pieces, constants.black_locations,
                             constants.white_pieces, constants.white_locations):
                return 1000000 - (10 - depth)  # checkmate, sooner is better
            return 0  # stalemate

        min_eval = float("inf")
        for piece_index, move in all_moves:
            snapshot = save_game_state()
            execute_move_sim_fast(piece_index, move, "black")
            eval = minimax(depth - 1, alpha, beta, True)
            restore_game_state(snapshot)
            if eval < min_eval:
                min_eval = eval
            if eval < beta:
                beta = eval
            if beta <= alpha:
                break
        return min_eval


def get_minimax_move(color, depth=3):
    best_score = -float("inf") if color == "white" else float("inf")
    best_move = None

    all_moves = [(pi, m) for pi, moves in get_all_valid_moves(color) for m in moves]

    # NN-guided move ordering at the root: one forward pass on the CURRENT
    # position (cheap, ~4ms), used to sort candidates before the search
    # loop. Falls back to unordered (previous behavior) if the network
    # isn't available -- see nn_policy.py for why this is root-only and
    # not applied at every search node.
    try:
        import sys as _sys
        nn_dir = getattr(constants, 'NN_BOT_DIR', None)
        if nn_dir and nn_dir not in _sys.path:
            _sys.path.insert(0, nn_dir)
        import nn_policy
        scorer = nn_policy.get_root_move_scorer(
            constants.white_pieces, constants.white_locations,
            constants.black_pieces, constants.black_locations, color)
    except Exception as _e:
        if not getattr(constants, '_nn_import_warning_shown', False):
            _msg = (f"[logic.py] Could not import nn_policy from "
                    f"constants.NN_BOT_DIR={getattr(constants, 'NN_BOT_DIR', None)!r} "
                    f"-- falling back to default move ordering. "
                    f"Reason: {type(_e).__name__}: {_e}")
            try:
                print(_msg)
            except UnicodeEncodeError:
                import sys as _sys2
                _enc = getattr(_sys2.stdout, 'encoding', None) or 'ascii'
                print(_msg.encode(_enc, errors='backslashreplace').decode(_enc, errors='replace'))
            constants._nn_import_warning_shown = True
        scorer = None

    if scorer is not None:
        locations = constants.white_locations if color == 'white' else constants.black_locations
        all_moves.sort(key=lambda pm: scorer.score(locations[pm[0]], pm[1]), reverse=True)

    # real alpha-beta bounds carried across root siblings (previously reset
    # to -inf/+inf for every candidate independently, which meant good
    # move ordering couldn't translate into any actual pruning speedup --
    # only into evaluating a better move first for its own sake)
    alpha = -float("inf")
    beta = float("inf")

    for piece_index, move in all_moves:
        snapshot = save_game_state()
        execute_move_sim_fast(piece_index, move, color)
        score = minimax(depth - 1, alpha, beta, maximizing=(color == "black"))
        restore_game_state(snapshot)

        if color == "white":
            print("MOVE:", constants.white_pieces[piece_index], num_to_lett[move[0]]+str(move[1]+1), "SCORE:", score)
        else:
            print("MOVE:", constants.black_pieces[piece_index], num_to_lett[move[0]]+str(move[1]+1), "SCORE:", score)

        if color == "white" and score > best_score:
            best_score = score
            best_move = (piece_index, move)
            alpha = max(alpha, best_score)
        elif color == "black" and score < best_score:
            best_score = score
            best_move = (piece_index, move)
            beta = min(beta, best_score)

    return best_move


def make_pst(values_14x14):
    """Convert a 14x14 list of lists into a (col, row) dict"""
    table = {}
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            table[(col, row)] = values_14x14[row][col]
    return table
    
WHITE_PAWN_PST = make_pst([
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 0  back rank
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 1  starting row
    [ 2,  2,  3,  3,  4,  4,  4,  4,  4,  4,  3,  3,  2,  2],  # row 2
    [ 3,  3,  4,  4,  6,  6,  6,  6,  6,  6,  4,  4,  3,  3],  # row 3
    [ 5,  5,  6,  6,  8,  8,  8,  8,  8,  8,  6,  6,  5,  5],  # row 4
    [ 7,  7,  8,  8, 10, 10, 10, 10, 10, 10,  8,  8,  7,  7],  # row 5
    [ 9,  9, 10, 10, 12, 12, 12, 12, 12, 12, 10, 10,  9,  9],  # row 6
    [25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25],  # row 7  PRE-PROMOTION
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 8  PROMOTES HERE
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 9
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 10
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 11
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 12
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 13
])

# Black pawns are mirrored vertically
BLACK_PAWN_PST = make_pst(list(reversed([
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 0  back rank
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 1  starting row
    [ 2,  2,  3,  3,  4,  4,  4,  4,  4,  4,  3,  3,  2,  2],  # row 2
    [ 3,  3,  4,  4,  6,  6,  6,  6,  6,  6,  4,  4,  3,  3],  # row 3
    [ 5,  5,  6,  6,  8,  8,  8,  8,  8,  8,  6,  6,  5,  5],  # row 4
    [ 7,  7,  8,  8, 10, 10, 10, 10, 10, 10,  8,  8,  7,  7],  # row 5
    [ 9,  9, 10, 10, 12, 12, 12, 12, 12, 12, 10, 10,  9,  9],  # row 6
    [25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25],  # row 7  PRE-PROMOTION
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 8  PROMOTES HERE
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 9
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 10
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 11
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 12
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 13
])))

# ── KNIGHT ─────────────────────────────────────────────────────────────────────
# Knights are bad on edges, good in center
KNIGHT_PST = make_pst([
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
])

# ── BISHOP ─────────────────────────────────────────────────────────────────────
# Bishops like open diagonals, mild center preference
BISHOP_PST = make_pst([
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
])

# ── ROOK ───────────────────────────────────────────────────────────────────────
# Rooks like open files and 7th/8th rank
WHITE_ROOK_PST = make_pst([
    [ 0,  0,  0,  2,  2,  2,  2,  2,  2,  2,  2,  0,  0,  0],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [-1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0, -1],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
    [ 2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2,  2],  # 7th rank
    [ 4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4],  # 8th rank
    [ 4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4,  4],
    [ 0,  0,  0,  2,  2,  2,  2,  2,  2,  2,  2,  0,  0,  0],
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],
])

BLACK_ROOK_PST = make_pst(list(reversed([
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
])))

# ── QUEEN ──────────────────────────────────────────────────────────────────────
# Queen likes center but shouldn't come out too early (hard to encode, so mild center bias)
QUEEN_PST = make_pst([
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
])

# ── KING ───────────────────────────────────────────────────────────────────────
# King should hide in corner early game
WHITE_KING_PST = make_pst([
    [ 6,  8,  8,  4,  2,  0,  0,  0,  0,  0,  2,  4,  8,  6],  # back rank — castled spots are good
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
])

BLACK_KING_PST = make_pst(list(reversed([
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
])))

# ── FAIRY PIECES ───────────────────────────────────────────────────────────────
# These all have huge range so strong center bias

# Amazon (queen + knight) — very powerful, strong center
AMAZON_PST = make_pst([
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
])

# Archbishop (bishop + knight) — likes center and diagonals
ARCHBISHOP_PST = make_pst([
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
])

# Chancellor (rook + knight) — likes open files and center
CHANCELLOR_PST = make_pst([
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
])

# General (king moves + knight) — should stay safe but active
WHITE_GENERAL_PST = make_pst([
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
])

BLACK_GENERAL_PST = make_pst(list(reversed([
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
])))

# Camel (3,1 leaper) — needs center to have targets, bad on edges
CAMEL_PST = make_pst([
    [-8, -6, -5, -4, -4, -4, -4, -4, -4, -4, -4, -5, -6, -8],
    [-6, -4, -3, -2, -2, -2, -2, -2, -2, -2, -2, -3, -4, -6],
    [-5, -3,  0,  2,  3,  3,  3,  3,  3,  3,  2,  0, -3, -5],
    [-4, -2,  2,  5,  6,  7,  7,  7,  7,  6,  5,  2, -2, -4],
    [-4, -2,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3, -2, -4],
    [-4, -2,  3,  7,  9, 10, 11, 11, 10,  9,  7,  3, -2, -4],
    [-4, -2,  3,  7,  9, 11, 12, 12, 11,  9,  7,  3, -2, -4],
    [-4, -2,  3,  7,  9, 11, 12, 12, 11,  9,  7,  3, -2, -4],
    [-4, -2,  3,  6,  8,  9,  9,  9,  9,  8,  6,  3, -2, -4],
    [-4, -2,  2,  5,  6,  7,  7,  7,  7,  6,  5,  2, -2, -4],
    [-5, -3,  0,  2,  3,  3,  3,  3,  3,  3,  2,  0, -3, -5],
    [-6, -4, -3, -2, -2, -2, -2, -2, -2, -2, -2, -3, -4, -6],
    [-8, -6, -5, -4, -4, -4, -4, -4, -4, -4, -4, -5, -6, -8],
    [-8, -6, -5, -4, -4, -4, -4, -4, -4, -4, -4, -5, -6, -8],
])

# ── LOOKUP TABLE ───────────────────────────────────────────────────────────────
WHITE_PST = {
    'pawn':       WHITE_PAWN_PST,
    'knight':     KNIGHT_PST,
    'bishop':     BISHOP_PST,
    'rook':       WHITE_ROOK_PST,
    'queen':      QUEEN_PST,
    'king':       WHITE_KING_PST,
    'amazon':     AMAZON_PST,
    'archbishop': ARCHBISHOP_PST,
    'chancellor': CHANCELLOR_PST,
    'general':    WHITE_GENERAL_PST,
    'camel':      CAMEL_PST,
}

BLACK_PST = {
    'pawn':       BLACK_PAWN_PST,
    'knight':     KNIGHT_PST,
    'bishop':     BISHOP_PST,
    'rook':       BLACK_ROOK_PST,
    'queen':      QUEEN_PST,
    'king':       BLACK_KING_PST,
    'amazon':     AMAZON_PST,
    'archbishop': ARCHBISHOP_PST,
    'chancellor': CHANCELLOR_PST,
    'general':    BLACK_GENERAL_PST,
    'camel':      CAMEL_PST,
}

def evaluate_position():
    score = 0
    for i, piece in enumerate(constants.white_pieces):
        loc = constants.white_locations[i]
        score += PIECE_VALUES[piece] + WHITE_PST[piece][loc]
    for i, piece in enumerate(constants.black_pieces):
        loc = constants.black_locations[i]
        score -= PIECE_VALUES[piece] + BLACK_PST[piece][loc]
    return score

def evaluate():
    return evaluate_position()  # replaces evaluate_material() + evaluate_mobility()        