# main.py — game loop.
# All game state lives in `board` (Board instance).
# UI state lives in the `ui` dict.

import pygame
from constants import screen, timer, fps, medium_font, font
from board import Board, BOARD_SIZE, NUM_TO_LETT
from GUI import (draw_board, draw_coordinates, draw_valid, draw_selection,
                 draw_check, draw_pieces, draw_captured, draw_game_over,
                 draw_rotate_button, draw_ai_toggles)

pygame.display.set_caption('Chess Game')
pygame.init()

# ── GAME OBJECTS ───────────────────────────────────────────────────────────────
board = Board()

# ── UI STATE (pure display / input — no game logic here) ──────────────────────
ui = {
    'turn_step':  0,      # 0=white select, 1=white dest, 2=black select, 3=black dest
    'selection':  100,    # index of selected piece (100 = nothing)
    'valid_moves': [],
    'rotate':     True,
    'white_ai':   False,
    'black_ai':   True,
    'ai_timer':   0,
    'move_number': 1,
}

# ── HELPERS ────────────────────────────────────────────────────────────────────
def screen_to_board(pos):
    x = pos[0] // 58  # SQUARE_SIZE
    y = pos[1] // 58
    if ui['rotate']:
        x = BOARD_SIZE - 1 - x
        y = BOARD_SIZE - 1 - y
    return (x, y)


def select_piece(click, color):
    locs = board.white_locations if color == 'white' else board.black_locations
    if click in locs:
        ui['selection'] = locs.index(click)
        if color == 'white' and ui['turn_step'] == 0:
            ui['turn_step'] = 1
        elif color == 'black' and ui['turn_step'] == 2:
            ui['turn_step'] = 3
        ui['valid_moves'] = board.legal_moves_for(ui['selection'], color)
        return True
    return False


def execute_human_move(click, color):
    if ui['selection'] == 100:
        return
    if click not in ui['valid_moves']:
        return

    notation = board.make_move(ui['selection'], click, color)

    if color == 'white':
        print(f"{ui['move_number']}.")
        print(notation)
        ui['turn_step'] = 2
    else:
        print(notation)
        print()
        print(f"Eval: {board.evaluate()}")
        ui['turn_step'] = 0
        ui['move_number'] += 1

    ui['selection']   = 100
    ui['valid_moves'] = []


def execute_ai_move(color):
    if color == 'white':
        result = board.best_move('white', depth=4)
    else:
        result = board.best_move('black', depth=4)

    if result is None:
        return

    pi, move = result
    notation = board.make_move(pi, move, color)

    if color == 'white':
        print(f"{ui['move_number']}.")
        print(notation)
        ui['turn_step'] = 2
    else:
        print(notation)
        print()
        print(f"Eval: {board.evaluate()}")
        ui['turn_step'] = 0
        ui['move_number'] += 1

    ui['selection']   = 100
    ui['valid_moves'] = []


# ── MAIN LOOP ──────────────────────────────────────────────────────────────────
run = True
while run:
    timer.tick(fps)
    screen.fill('dark gray')

    draw_board(ui)
    draw_coordinates(ui['rotate'])
    draw_valid(ui['valid_moves'], ui['rotate'])
    draw_selection(board, ui)
    draw_check(board, ui)
    draw_pieces(board, ui['rotate'])
    draw_captured(board, ui['rotate'])
    rotate_btn = draw_rotate_button()
    w_ai_btn, b_ai_btn = draw_ai_toggles(ui['white_ai'], ui['black_ai'])

    # ── AI move with delay ──
    if ui['ai_timer'] > 0:
        ui['ai_timer'] -= 1
        if ui['ai_timer'] == 0 and not board.game_over:
            if ui['turn_step'] == 0 and ui['white_ai']:
                execute_ai_move('white')
            elif ui['turn_step'] == 2 and ui['black_ai']:
                execute_ai_move('black')

    # Queue AI turn
    if ui['ai_timer'] == 0 and not board.game_over:
        if ui['turn_step'] == 0 and ui['white_ai']:
            ui['ai_timer'] = 30
        elif ui['turn_step'] == 2 and ui['black_ai']:
            ui['ai_timer'] = 30

    # ── Game over overlay ──
    if board.game_over:
        draw_game_over(board)

    # ── EVENTS ──
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                ui['rotate'] = not ui['rotate']
            if event.key == pygame.K_RETURN and board.game_over:
                board = Board()
                ui['turn_step']   = 0
                ui['selection']   = 100
                ui['valid_moves'] = []
                ui['move_number'] = 1
                ui['ai_timer']    = 0

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos

            # Rotate button
            if rotate_btn.collidepoint(pos):
                ui['rotate'] = not ui['rotate']
                continue
            # AI toggles
            if w_ai_btn.collidepoint(pos):
                ui['white_ai'] = not ui['white_ai']
                continue
            if b_ai_btn.collidepoint(pos):
                ui['black_ai'] = not ui['black_ai']
                continue

            if board.game_over:
                continue

            click = screen_to_board(pos)

            # Outside board
            if not (0 <= click[0] < BOARD_SIZE and 0 <= click[1] < BOARD_SIZE):
                continue

            # White human turn
            if ui['turn_step'] <= 1 and not ui['white_ai']:
                if ui['turn_step'] == 0 or ui['selection'] == 100:
                    select_piece(click, 'white')
                elif click in ui['valid_moves']:
                    execute_human_move(click, 'white')
                else:
                    # Try re-selecting a different piece
                    select_piece(click, 'white')

            # Black human turn
            elif ui['turn_step'] >= 2 and not ui['black_ai']:
                if ui['turn_step'] == 2 or ui['selection'] == 100:
                    select_piece(click, 'black')
                elif click in ui['valid_moves']:
                    execute_human_move(click, 'black')
                else:
                    select_piece(click, 'black')

    pygame.display.flip()

pygame.quit()
