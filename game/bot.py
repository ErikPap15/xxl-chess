"""
bot.py -- AI opponents for the chess game.

Everything in this file is about CHOOSING a move for the computer to
play; it has no say in what moves are legally allowed (that's logic.py's
job). This module contains:

  - Position evaluation (material + piece-square tables)
  - The minimax/alpha-beta search bot (get_minimax_move), including its
    supporting fast/cached move generation and the optional neural-net
    root move-ordering hook (see nn_policy.py)
  - The simple random-move bot (execute_random_move)
  - Lightweight game-state snapshot/restore helpers used only by the
    search to undo simulated moves

logic.py has no dependency on this module. This module depends on
logic.py for move generation and rule-checking primitives.
"""

# Importing Modules
from constants import *
import constants
import random

from logic import (
    check_options,
    get_attacked_squares,
    remove_pinned_moves,
    king_in_check,
    is_checkmate,
    get_castle_type,
    handle_castling,
    track_piece_movement,
    handle_capture,
    check_pawn_promotion,
)

# ==================== RANDOM MOVE BOT ====================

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

# execute_move_sim: legacy/unused simulate-a-full-move helper (superseded
# by execute_move_sim_fast below, which the search actually uses). Kept
# here rather than deleted since it mirrors execute_move()'s side effects
# exactly and may still be handy for debugging the AI's moves.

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

# ==================== SMART BOT ====================
#
# Scores are always from WHITE's point of view: positive = good for White,
# negative = good for Black. White is the maximizing player in minimax,
# Black the minimizing one.

def evaluate_material():
    """Material balance: sum of White's piece values minus Black's."""
    score = 0

    for p in constants.white_pieces:
        score += PIECE_VALUES[p]

    for p in constants.black_pieces:
        score -= PIECE_VALUES[p]

    return score

def evaluate_mobility():
    """Weighted count of available moves, White minus Black (not used by
    the current evaluate(), kept for experiments)."""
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
    """Snapshot the parts of the game state a simulated move can change,
    so the search can undo the move with restore_game_state()."""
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
    """Undo a simulated move by restoring a save_game_state() snapshot."""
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

    # The position just changed (back to whatever it was at snapshot
    # time), so any cached options/attacked-squares data computed for
    # the position we're undoing is now wrong and must be thrown away.
    # Without this, the caches keep holding a snapshot from deep inside
    # the search tree even after get_minimax_move() returns and the real
    # board is restored -- and since get_attacked_squares() is also used
    # by ordinary (non-AI) check_king()/check_options() calls, that stale
    # data leaks into real gameplay and can misreport check/checkmate.
    constants.invalidate_move_caches()

def execute_move_sim_fast(piece_index, move, color):
    """Play a move on the board for the SEARCH only: capture, move, castle
    the rook, auto-promote to queen. Skips everything the search doesn't
    need (notation, captured tray, checkmate test, castling-rights
    flags), which makes it much faster than logic.execute_move()."""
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
    constants.invalidate_move_caches()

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
    """Minimal move + capture helper (older; the search now uses
    execute_move_sim_fast instead)."""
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
    """Higher = search first. Captures are scored by the value of the
    piece captured (most valuable victim first); quiet moves score 0."""
    enemy_color = "black" if color == "white" else "white"
    enemy_pieces = constants.black_pieces if color == "white" else constants.white_pieces
    enemy_idx_map = get_cached_sq_index(enemy_color)
    if move in enemy_idx_map:
        idx = enemy_idx_map[move]
        return PIECE_VALUES[enemy_pieces[idx]]  # captures ordered by piece value
    return 0

def _side_in_check(color):
    """Cheap check -- reuses the attacked-squares cache that's already a
    byproduct of get_all_valid_moves_fast()'s own king-move generation,
    so this doesn't cost a fresh recompute in the common case."""
    pieces = constants.white_pieces if color == 'white' else constants.black_pieces
    locations = constants.white_locations if color == 'white' else constants.black_locations
    if 'king' not in pieces:
        return False
    king_pos = locations[pieces.index('king')]
    enemy_color = 'black' if color == 'white' else 'white'
    enemy_pieces = constants.black_pieces if color == 'white' else constants.white_pieces
    enemy_locations = constants.black_locations if color == 'white' else constants.white_locations
    attacked = get_attacked_squares(enemy_pieces, enemy_locations, enemy_color)
    return king_pos in attacked


def get_capture_moves(color):
    """Pseudo-legal CAPTURES only, for quiescence search when NOT in
    check. (When in check, quiescence() uses get_all_valid_moves_fast's
    full, already-check-escape-filtered move list instead -- you can't
    'stand pat' out of check just because no capture resolves it; a
    non-capturing block or king move might be the only way out.)"""
    enemy_color = 'black' if color == 'white' else 'white'
    enemy_idx_map = get_cached_sq_index(enemy_color)
    captures = []
    for piece_index, moves in get_all_valid_moves_fast(color):
        capture_moves = [m for m in moves if m in enemy_idx_map]
        if capture_moves:
            captures.append((piece_index, capture_moves))
    return captures


MAX_QUIESCENCE_PLIES = 8  # safety cap against runaway capture chains in
                           # chaotic positions -- captures naturally taper
                           # off as material is exchanged, but this bounds
                           # the worst case


def quiescence(alpha, beta, maximizing, qdepth=0):
    """Extends the search past the nominal depth limit through captures
    (and, if in check, all real escapes) until the position is 'quiet' --
    fixes the horizon effect, where stopping mid-capture-sequence at a
    fixed depth can badly misjudge a position (e.g. handing over a piece
    for free right as the search boundary hits, one ply before the
    recapture would have been considered)."""
    color = 'white' if maximizing else 'black'
    in_check = _side_in_check(color)

    if in_check:
        # can't stand pat while in check -- must search every real escape
        stand_pat = None
        candidates = [(pi, m) for pi, ms in get_all_valid_moves_fast(color) for m in ms]
        if not candidates:
            # checkmate right at the search horizon
            return (-1000000 + qdepth) if maximizing else (1000000 - qdepth)
    else:
        stand_pat = evaluate()
        if maximizing:
            if stand_pat >= beta:
                return beta
            alpha = max(alpha, stand_pat)
        else:
            if stand_pat <= alpha:
                return alpha
            beta = min(beta, stand_pat)

        if qdepth >= MAX_QUIESCENCE_PLIES:
            return stand_pat

        candidates = [(pi, m) for pi, ms in get_capture_moves(color) for m in ms]
        if not candidates:
            return stand_pat

    ordered = sorted(candidates, key=lambda x: score_move_for_ordering(x[1], color), reverse=True)

    # delta pruning margin: extra safety cushion (on the same rough scale
    # as PIECE_VALUES) so we don't prune away a capture that could still
    # matter for positional reasons beyond raw material
    DELTA_MARGIN = 200

    for piece_index, move in ordered:
        if not in_check and stand_pat is not None:
            enemy_color = 'black' if color == 'white' else 'white'
            enemy_idx_map = get_cached_sq_index(enemy_color)
            if move in enemy_idx_map:
                enemy_pieces = constants.black_pieces if color == 'white' else constants.white_pieces
                captured_value = PIECE_VALUES[enemy_pieces[enemy_idx_map[move]]]
                if maximizing and stand_pat + captured_value + DELTA_MARGIN < alpha:
                    continue  # even winning this piece outright can't raise alpha
                if not maximizing and stand_pat - captured_value - DELTA_MARGIN > beta:
                    continue

        snapshot = save_game_state()
        execute_move_sim_fast(piece_index, move, color)
        score = quiescence(alpha, beta, not maximizing, qdepth + 1)
        restore_game_state(snapshot)

        if maximizing:
            alpha = max(alpha, score)
        else:
            beta = min(beta, score)
        if alpha >= beta:
            break

    return alpha if maximizing else beta


import random as _random

# --------------------- Transposition table ---------------------
#
# Two different move orders can reach the exact same position (a
# "transposition") -- right now the search re-explores every one of
# those from scratch. Caching (position -> already-computed result)
# avoids that redundant work, and lets a stored best move help order
# moves even when the cached score itself isn't deep enough to reuse
# directly.
#
# Hash includes: every piece's (square, type, color), side to move, and
# castling rights. Two positions with identical pieces but different
# castling rights are NOT the same position for search purposes (the
# set of legal moves differs), so castling rights have to be part of the
# key or a cached score/move could be wrongly reused across them. En
# passant isn't in the hash because this engine doesn't implement it --
# nothing to account for.

_rng = _random.Random(0xC0FFEE)  # fixed seed -- deterministic across runs,
                                   # which matters for reproducing search results
_PIECE_CODE = {p: i for i, p in enumerate([
    'pawn', 'queen', 'king', 'knight', 'rook', 'bishop',
    'amazon', 'archbishop', 'chancellor', 'camel', 'general'
])}
ZOBRIST_PIECE = [[[_rng.getrandbits(64) for _ in range(11)] for _ in range(2)] for _ in range(196)]
ZOBRIST_SIDE = _rng.getrandbits(64)
ZOBRIST_CASTLE = [_rng.getrandbits(64) for _ in range(6)]  # white_king_moved,
    # black_king_moved, white_rook_left, white_rook_right, black_rook_left, black_rook_right


def compute_zobrist_hash(color_to_move):
    """Computed fresh each call (O(~56 pieces), not incrementally
    maintained through moves) -- simpler and safer than threading
    incremental updates through every move/capture/castle/promotion path,
    at a cost that's small relative to the rest of a search node's work."""
    h = 0
    for p, (c, r) in zip(constants.white_pieces, constants.white_locations):
        h ^= ZOBRIST_PIECE[r * 14 + c][0][_PIECE_CODE[p]]
    for p, (c, r) in zip(constants.black_pieces, constants.black_locations):
        h ^= ZOBRIST_PIECE[r * 14 + c][1][_PIECE_CODE[p]]
    if color_to_move == 'black':
        h ^= ZOBRIST_SIDE
    if constants.white_king_moved:
        h ^= ZOBRIST_CASTLE[0]
    if constants.black_king_moved:
        h ^= ZOBRIST_CASTLE[1]
    if constants.white_rook_moved['left']:
        h ^= ZOBRIST_CASTLE[2]
    if constants.white_rook_moved['right']:
        h ^= ZOBRIST_CASTLE[3]
    if constants.black_rook_moved['left']:
        h ^= ZOBRIST_CASTLE[4]
    if constants.black_rook_moved['right']:
        h ^= ZOBRIST_CASTLE[5]
    return h


# entry: hash -> (depth_searched, score, flag, best_move)
# flag: 0 = EXACT, 1 = LOWERBOUND (fail-high, real score >= this), 2 = UPPERBOUND (fail-low, real score <= this)
TT_EXACT, TT_LOWERBOUND, TT_UPPERBOUND = 0, 1, 2
transposition_table = {}
TT_MAX_ENTRIES = 2_000_000  # crude memory bound -- clear the whole table
                             # rather than any fancier eviction policy


def tt_store(h, depth, score, flag, best_move):
    if len(transposition_table) > TT_MAX_ENTRIES:
        transposition_table.clear()
    transposition_table[h] = (depth, score, flag, best_move)


def tt_lookup(h):
    return transposition_table.get(h)


# --------------------- Killer moves / history heuristic ---------------------
#
# score_move_for_ordering() only scores CAPTURES (MVV-style) -- every quiet
# (non-capture) move currently gets the same score of 0, so they're tried
# in whatever arbitrary order get_all_valid_moves_fast() happened to
# produce them in. These two techniques specifically improve ordering
# among quiet moves, which captures-only scoring can't help with:
#
# - Killer moves: a quiet move that caused a beta cutoff at a given
#   remaining-depth in one branch is often ALSO strong in a *different*
#   branch at that same remaining-depth (sibling positions in the tree
#   often share similar tactical themes/threats). Two slots per depth,
#   most-recent-first.
# - History heuristic: a longer-lived, coarser signal -- accumulates a
#   score per (color, from_square, to_square) every time that quiet move
#   causes a cutoff ANYWHERE in the search, weighted by how deep the
#   cutoff was (deeper cutoffs count for more). Used as a tiebreaker
#   below killer moves.
#
# Neither affects correctness -- they're purely move-ordering hints, so
# even a "wrong" suggestion just costs a little wasted ordering effort,
# never an incorrect result.

killer_moves = {}    # depth -> [(from_square, to_square), ...] up to 2 entries
history_table = {}   # (color, from_square, to_square) -> accumulated score


def record_cutoff(color, from_sq, move, depth):
    """Remember a quiet move that caused a beta cutoff (killer + history)."""
    km = killer_moves.setdefault(depth, [])
    key = (from_sq, move)
    if key not in km:
        km.insert(0, key)
        del km[2:]

    hkey = (color, from_sq, move)
    history_table[hkey] = history_table.get(hkey, 0) + depth * depth


def _ordering_key(piece_index, move, color, depth, locations):
    """Sort key for move ordering: captures first (by victim value), then
    killer moves, then moves with a high history score."""
    capture_score = score_move_for_ordering(move, color)
    if capture_score > 0:
        return (capture_score, 0, 0)  # captures always sort above quiet moves

    from_sq = locations[piece_index]
    is_killer = 1 if (from_sq, move) in killer_moves.get(depth, []) else 0
    hist = history_table.get((color, from_sq, move), 0)
    return (0, is_killer, hist)


def minimax(depth, alpha, beta, maximizing):
    """Alpha-beta minimax search.

    depth       -- plies left to search; at 0 we switch to quiescence()
    alpha/beta  -- the usual search window (best score each side is
                   already guaranteed elsewhere in the tree)
    maximizing  -- True when it's White to move

    Returns the score of the position (White's point of view). Uses the
    transposition table, killer/history move ordering, futility pruning
    and quiescence search to search deeper in the same time.
    """

    MAX_MOVES_PER_NODE = 1000

    if depth == 0:
        return quiescence(alpha, beta, maximizing)

    color = "white" if maximizing else "black"
    original_alpha = alpha
    original_beta = beta

    tt_hash = compute_zobrist_hash(color)
    tt_entry = tt_lookup(tt_hash)
    tt_best_move = None
    if tt_entry is not None:
        stored_depth, stored_score, flag, stored_move = tt_entry
        tt_best_move = stored_move
        if stored_depth >= depth:
            if flag == TT_EXACT:
                return stored_score
            elif flag == TT_LOWERBOUND:
                alpha = max(alpha, stored_score)
            elif flag == TT_UPPERBOUND:
                beta = min(beta, stored_score)
            if alpha >= beta:
                return stored_score

    locations = constants.white_locations if maximizing else constants.black_locations
    raw = [(pi, m) for pi, moves in get_all_valid_moves_fast(color) for m in moves]
    all_moves = sorted(raw, key=lambda x: _ordering_key(x[0], x[1], color, depth, locations), reverse=True)[:MAX_MOVES_PER_NODE]

    # try the TT's remembered best move first, even if its stored depth
    # wasn't deep enough to trust the SCORE -- a move that was good here
    # before is usually still worth trying first now
    if tt_best_move is not None and tt_best_move in all_moves:
        all_moves.remove(tt_best_move)
        all_moves.insert(0, tt_best_move)

    # terminal node check
    if not all_moves:
        pieces = constants.white_pieces if maximizing else constants.black_pieces
        locations = constants.white_locations if maximizing else constants.black_locations
        enemy_pieces = constants.black_pieces if maximizing else constants.white_pieces
        enemy_locations = constants.black_locations if maximizing else constants.white_locations
        if king_in_check(color, pieces, locations, enemy_pieces, enemy_locations):
            score = (-1000000 + (10 - depth)) if maximizing else (1000000 - (10 - depth))
        else:
            score = 0  # stalemate
        tt_store(tt_hash, depth, score, TT_EXACT, None)
        return score

    # Futility pruning: one ply before the horizon, if the position already
    # looks hopeless enough (even generously) that a QUIET move couldn't
    # plausibly change that, skip searching quiet moves here entirely --
    # only captures get a chance to prove they swing things. This is what
    # actually targets the Amazon-branching-factor problem: most of an
    # amazon's many quiet repositioning moves don't change the evaluation
    # enough to matter, so there's no need to pay for searching each one.
    FUTILITY_MARGIN = 300
    futility_prune_quiets = False
    futility_eval = None
    if depth == 1 and not _side_in_check(color):
        futility_eval = evaluate()
        if maximizing and futility_eval + FUTILITY_MARGIN <= alpha:
            futility_prune_quiets = True
        elif not maximizing and futility_eval - FUTILITY_MARGIN >= beta:
            futility_prune_quiets = True

    best_score = -float("inf") if maximizing else float("inf")
    best_move = None
    any_searched = False
    enemy_color = "black" if maximizing else "white"
    for piece_index, move in all_moves:
        cur_locations = constants.white_locations if maximizing else constants.black_locations
        is_capture = move in get_cached_sq_index(enemy_color)
        from_sq = cur_locations[piece_index]

        if futility_prune_quiets and not is_capture:
            continue

        any_searched = True
        snapshot = save_game_state()
        execute_move_sim_fast(piece_index, move, color)
        eval = minimax(depth - 1, alpha, beta, not maximizing)
        restore_game_state(snapshot)

        if maximizing:
            if eval > best_score:
                best_score = eval
                best_move = (piece_index, move)
            if eval > alpha:
                alpha = eval
        else:
            if eval < best_score:
                best_score = eval
                best_move = (piece_index, move)
            if eval < beta:
                beta = eval

        if beta <= alpha:
            if not is_capture:
                record_cutoff(color, from_sq, move, depth)
            break

    if not any_searched:
        # every candidate got futility-pruned away (no captures existed to
        # fall back on) -- return the static eval that justified pruning,
        # rather than leaving best_score at its unsearched -inf/+inf default
        best_score = futility_eval

    if best_score <= original_alpha:
        flag = TT_UPPERBOUND
    elif best_score >= original_beta:
        flag = TT_LOWERBOUND
    else:
        flag = TT_EXACT
    tt_store(tt_hash, depth, best_score, flag, best_move)

    return best_score


def get_minimax_move(color, depth=3):
    """Entry point for the AI: return the best move for `color` as
    (piece_index, target_square), or None if there are no legal moves.

    Root moves come from the fully legal generator, optionally sorted by
    the neural network, then each is searched with minimax(). Every root
    move and its score are printed to the console.
    """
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
            _msg = (f"[bot.py] Could not import nn_policy from "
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


# ==================== PIECE-SQUARE TABLES ====================
#
# A piece-square table (PST) gives a small bonus or penalty for a piece
# standing on a given square, e.g. knights are worth more in the centre
# than on the rim. Each table is written as 14 rows (row 0 = White's back
# rank at the top of the list) x 14 columns. Tables for pieces whose
# ideal squares depend on the side (pawn, rook, king, general) have a
# vertically mirrored copy for Black.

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
    [25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25],  # row 7  promotion row (pawn becomes a queen here, so this bonus is never actually used)
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 8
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
    [25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25],  # row 7  promotion row (pawn becomes a queen here, so this bonus is never actually used)
    [ 0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0],  # row 8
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
    """Material + piece-square bonuses, White minus Black."""
    score = 0
    for i, piece in enumerate(constants.white_pieces):
        loc = constants.white_locations[i]
        score += PIECE_VALUES[piece] + WHITE_PST[piece][loc]
    for i, piece in enumerate(constants.black_pieces):
        loc = constants.black_locations[i]
        score -= PIECE_VALUES[piece] + BLACK_PST[piece][loc]
    return score

def evaluate():
    """Static evaluation used by the search (White's point of view)."""
    return evaluate_position()  # replaces evaluate_material() + evaluate_mobility()        