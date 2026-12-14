"""
extract.py -- turn PGN game records into the training dataset (.npz).

Replays every game with a headless copy of the game engine and records,
for each move played by a player rated 1800+, the board before the move,
the from/to squares, whether it promoted, who moved and how the game
ended for them. See ../data/DATASET.md for the output format.

NOTE: this script needs three helper modules that are NOT in this
repository -- logic_extract.py (headless copy of game/logic.py),
headless_constants.py (no-pygame copy of game/constants.py) and
replay_validate.py (the PGN move parser) -- and it reads PGNs from a
hard-coded folder below. It is kept as a record of how the dataset was
built; the finished dataset is already in ../data/.

Usage:  python extract.py <start_game_idx> <end_game_idx> <output.npz>
"""
import re
import glob
import sys
import numpy as np

sys.path.insert(0, '/home/claude/xxlchess')
import logic_extract as logic
import headless_constants as constants
from replay_validate import iter_games, parse_move, find_piece_index, MOVE_RE, CASTLE_RE, END_MARKERS

PIECE_TO_CODE = {p: i + 1 for i, p in enumerate(constants.piece_list)}  # 1..11
# white codes 1-11, black codes 12-22, 0 = empty


def encode_board():
    """Current position -> (196,) int8 array, index row*14+col.
    0 = empty, 1-11 = white pieces, 12-22 = black pieces."""
    board = np.zeros(196, dtype=np.int8)
    for p, (c, r) in zip(constants.white_pieces, constants.white_locations):
        board[r * 14 + c] = PIECE_TO_CODE[p]
    for p, (c, r) in zip(constants.black_pieces, constants.black_locations):
        board[r * 14 + c] = PIECE_TO_CODE[p] + 11
    return board


def extract_game(lines, white_elo, black_elo, result):
    """Returns list of (board196, from_sq, to_sq, promo_flag, mover_color, mover_result)"""
    logic.reset_game()
    move_number = 1
    examples = []

    line_re = re.compile(r'^\d+\.\s*(\S+)(?:\s*\.\.\s*(\S+))?')

    # mover_result: +1 win, -1 loss, 0 draw, from the perspective of whoever moves
    if result == '1-0':
        res_for = {'white': 1, 'black': -1}
    elif result == '0-1':
        res_for = {'white': -1, 'black': 1}
    else:
        res_for = {'white': 0, 'black': 0}

    for line in lines:
        line = line.strip()
        m = line_re.match(line)
        if not m:
            continue
        wtok, btok = m.group(1), m.group(2)

        for tok, color, elo in ((wtok, 'white', white_elo), (btok, 'black', black_elo)):
            if tok is None:
                continue
            parsed = parse_move(tok)
            if parsed is None or parsed == 'UNPARSEABLE':
                if parsed == 'UNPARSEABLE':
                    return examples  # stop at first unparseable token, keep what we have
                continue

            if color == 'white':
                pieces, locations = constants.white_pieces, constants.white_locations
            else:
                pieces, locations = constants.black_pieces, constants.black_locations

            if 'castle' in parsed:
                king_idx = pieces.index('king') if 'king' in pieces else None
                if king_idx is None:
                    return examples
                constants.selection = king_idx
                kx, ky = locations[king_idx]
                is_ooo = parsed['castle'] in ('O-O-O', '0-0-0')
                target = (kx + 5, ky) if is_ooo else (kx - 5, ky)
                legal = logic.check_valid_moves(king_idx, constants.turn_step,
                                                  constants.white_options, constants.black_options)
                if target not in legal:
                    return examples

                if elo is not None and elo >= 1800:
                    kx, ky = locations[king_idx]
                    king_from_idx = ky * 14 + kx
                    king_to_idx = target[1] * 14 + target[0]
                    examples.append((encode_board(), king_from_idx, king_to_idx,
                                      0, color, res_for[color]))
                logic.execute_move_sim(target, color, move_number)
                if color == 'black':
                    move_number += 1
                continue

            piece_idx = find_piece_index(parsed['piece'], parsed['from_sq'], pieces, locations)
            if piece_idx is None:
                return examples

            constants.selection = piece_idx
            legal = logic.check_valid_moves(piece_idx, constants.turn_step,
                                              constants.white_options, constants.black_options)
            if parsed['to_sq'] not in legal:
                return examples

            if elo is not None and elo >= 1800:
                fr = parsed['from_sq']
                to = parsed['to_sq']
                from_idx = fr[1] * 14 + fr[0]
                to_idx = to[1] * 14 + to[0]
                promo_flag = 1 if parsed['promo'] else 0
                examples.append((encode_board(), from_idx, to_idx, promo_flag, color, res_for[color]))

            logic.execute_move_sim(parsed['to_sq'], color, move_number)
            if color == 'black':
                move_number += 1

    return examples


def get_result(game_text):
    """The PGN [Result "..."] tag, e.g. '1-0', or '*' if missing."""
    m = re.search(r'\[Result "([^"]+)"\]', game_text)
    return m.group(1) if m else '*'


if __name__ == '__main__':
    start = int(sys.argv[1])
    end = int(sys.argv[2])
    out_path = sys.argv[3]

    files = sorted(glob.glob('/home/claude/xxlchess/*.pgn'))
    all_games = []
    for f in files:
        text = open(f, encoding='utf-8', errors='replace').read()
        for g in text.split('[GameNr')[1:]:
            wm = re.search(r'\[WhiteElo "(\d+)"\]', g)
            bm = re.search(r'\[BlackElo "(\d+)"\]', g)
            we = int(wm.group(1)) if wm else None
            be = int(bm.group(1)) if bm else None
            result = get_result(g)
            parts = g.split('\n\n', 1)
            if len(parts) < 2:
                continue
            movetext = parts[1]
            all_games.append((we, be, result, movetext.split('\n')))

    boards, froms, tos, promos, colors, results = [], [], [], [], [], []
    n_games_processed = 0
    for we, be, result, lines in all_games[start:end]:
        exs = extract_game(lines, we, be, result)
        for board, fr, to, promo, color, res in exs:
            boards.append(board)
            froms.append(fr)
            tos.append(to)
            promos.append(promo)
            colors.append(0 if color == 'white' else 1)
            results.append(res)
        n_games_processed += 1

    np.savez_compressed(
        out_path,
        boards=np.array(boards, dtype=np.int8) if boards else np.zeros((0, 196), dtype=np.int8),
        froms=np.array(froms, dtype=np.int16),
        tos=np.array(tos, dtype=np.int16),
        promos=np.array(promos, dtype=np.int8),
        colors=np.array(colors, dtype=np.int8),
        results=np.array(results, dtype=np.int8),
    )
    print(f'games {start}:{end} -> {n_games_processed} processed, {len(boards)} examples -> {out_path}')
