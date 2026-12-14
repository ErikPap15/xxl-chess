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

def check_king(position, color, check_king_safety=True):
    moves_list = []

    if color == 'white':
        enemies_list = constants.black_locations
        friends_list = constants.white_locations
        enemy_pieces = constants.black_pieces
        enemy_color = 'black'
        king_moved = constants.white_king_moved
        rook_moved = constants.white_rook_moved
        row = 0
    else:
        enemies_list = constants.white_locations
        friends_list = constants.black_locations
        enemy_pieces = constants.white_pieces
        enemy_color = 'white'
        king_moved = constants.black_king_moved
        rook_moved = constants.black_rook_moved
        row = BOARD_SIZE - 1

    # normal king moves
    targets = [(1,0),(1,1),(1,-1),(-1,0),(-1,1),(-1,-1),(0,1),(0,-1)]

    for dx, dy in targets:
        target = (position[0] + dx, position[1] + dy)

        if not (0 <= target[0] < BOARD_SIZE and 0 <= target[1] < BOARD_SIZE):
            continue
        if target in friends_list:
            continue
        if check_king_safety:
            if square_is_attacked(target, enemy_pieces, enemies_list, enemy_color):
                continue
        moves_list.append(target)

    # ---------------- CASTLING ----------------
    if check_king_safety and not king_moved:
        # king must not be in check
        if not square_is_attacked(position, enemy_pieces, enemies_list, enemy_color):

            # amazon-side castle
            if not rook_moved['right']:
                path = [(position[0] + 1, row), (position[0] + 2, row)]
                if all(p not in friends_list + enemies_list for p in path):
                    if not any(square_is_attacked(p, enemy_pieces, enemies_list, enemy_color) for p in path):
                        moves_list.append((position[0] + 5, row))

            # king-side castle
            if not rook_moved['left']:
                path = [(position[0] - 1, row), (position[0] - 2, row), (position[0] - 3, row)]
                safe_squares = path[:2]
                if all(p not in friends_list + enemies_list for p in path):
                    if not any(square_is_attacked(p, enemy_pieces, enemies_list, enemy_color) for p in safe_squares):
                        moves_list.append((position[0] - 5, row))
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
    friends_list = constants.white_locations if color == 'white' else constants.black_locations
    enemies_list = constants.black_locations if color == 'white' else constants.white_locations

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
    friends_list = constants.white_locations if color == 'white' else constants.black_locations
    enemies_list = constants.black_locations if color == 'white' else constants.white_locations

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
        enemies = constants.black_locations
        friends = constants.white_locations
    else:
        direction = -1
        start_row = BLACK_PAWN_START
        enemies = constants.white_locations
        friends = constants.black_locations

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
        enemies_list = constants.black_locations
        friends_list = constants.white_locations
    else:
        friends_list = constants.black_locations
        enemies_list = constants.white_locations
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
        enemies_list = constants.black_locations
        friends_list = constants.white_locations
    else:
        friends_list = constants.black_locations
        enemies_list = constants.white_locations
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
    if piece == 'king' and abs(click_coords[0] - old_x) == 2:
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

def evaluate():
    return (
        evaluate_material()
        + evaluate_mobility()
    )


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


def minimax(depth, alpha, beta, maximizing):
    if constants.game_over:
        if constants.winner == "white":
            return 1000000
        elif constants.winner == "black":
            return -1000000
        else:
            return 0  # draw / stalemate

    if depth == 0:
        return evaluate()

    if maximizing:
        max_eval = -float("inf")
        for piece_index, moves in get_all_valid_moves("white"):
            for move in moves:
                snapshot = save_game_state()

                constants.selection = piece_index
                execute_move_sim(move, "white", 0)

                eval = minimax(depth - 1, alpha, beta, False)

                restore_game_state(snapshot)

                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)

                if beta <= alpha:
                    break
        return max_eval

    else:
        min_eval = float("inf")
        for piece_index, moves in get_all_valid_moves("black"):
            for move in moves:
                snapshot = save_game_state()

                constants.selection = piece_index
                execute_move_sim(move, "black", 0)

                eval = minimax(depth - 1, alpha, beta, True)

                restore_game_state(snapshot)

                min_eval = min(min_eval, eval)
                beta = min(beta, eval)

                if beta <= alpha:
                    break
        return min_eval


def get_minimax_move(color, depth=3):
    best_score = -float("inf") if color == "white" else float("inf")
    best_move = None

    all_moves = get_all_valid_moves(color)

    for piece_index, move_list in all_moves:
        for move in move_list:
            snapshot = save_game_state()

            constants.selection = piece_index
            execute_move_sim(move, color, 0)

            score = minimax(
                depth - 1,
                -float("inf"),
                float("inf"),
                maximizing=(color == "black")
            )

            restore_game_state(snapshot)

            print("MOVE:", piece_index, move, "SCORE:", score)

            if color == "white" and score > best_score:
                best_score = score
                best_move = (piece_index, move)

            elif color == "black" and score < best_score:
                best_score = score
                best_move = (piece_index, move)

    return best_move