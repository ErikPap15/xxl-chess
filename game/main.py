"""
main.py -- entry point and game loop for XXL Chess.

Run with:  python main.py   (from inside the game/ folder)

Each frame the loop:
  1. redraws the board, pieces, highlights and side panel,
  2. if it is the AI's turn, counts down a short delay and then asks the
     minimax bot (bot.py) for a move,
  3. handles mouse/keyboard input for human players.

All game state lives in the `constants` module (see constants.py); this
file only reads and writes it.
"""

# Importing Modules
import pygame
from constants import *
from GUI import *
from logic import *
from bot import *
import constants

# Initialising pygame module
pygame.init()

font = pygame.font.Font('freesansbold.ttf', 20)
medium_font = pygame.font.Font('freesansbold.ttf', 40)
big_font = pygame.font.Font('freesansbold.ttf', 50)

pygame.display.set_caption('Chess Game')

# Pre-compute every piece's pseudo-legal moves for the starting position
constants.black_options = check_options(constants.black_pieces, constants.black_locations, 'black')
constants.white_options = check_options(constants.white_pieces, constants.white_locations, 'white')
run = True

move = 1           # full-move number, printed next to the move notation
ai_move_timer = 0  # frames left before the AI plays (gives a visible pause)

# ==================== MAIN GAME LOOP ====================
while run:
    timer.tick(fps)

    # Promotion menu (pawns currently always auto-promote to a queen, so
    # this branch is effectively unused, but it is kept for future choices)
    if constants.check_pawn_promot[0]:
        screen.fill('dark gray')
        draw_board(constants.turn_step)
        draw_pieces()
        draw_promotion_menu()

    # ---- Draw the current frame ----
    screen.fill('dark gray')
    draw_board(constants.turn_step)
    draw_coordinates()
    if constants.selection != 100:
        # a piece is selected: show where it can legally go
        constants.valid_moves = check_valid_moves(constants.selection, constants.turn_step,
                                                   constants.white_options, constants.black_options)
        draw_valid(constants.valid_moves)
    draw_selection(constants.turn_step)
    draw_check(constants.turn_step)
    draw_pieces()
    draw_captured()
    rotate_button_rect = draw_rotate_button()
    white_ai_rect, black_ai_rect = draw_ai_toggles()

    # ---- AI move: runs once the delay timer reaches zero ----
    if ai_move_timer > 0:
        ai_move_timer -= 1
        if ai_move_timer == 0:

            # White AI (minimax search, 4 plies deep)
            if constants.turn_step <= 1 and constants.white_is_ai:
                # print(get_all_valid_moves('white'))
                best = get_minimax_move("white", depth=4)
                if best:
                    piece_index, move_to = best
                    constants.selection = piece_index
                    execute_move(move_to, "white", move)

                # Alternative: random-move bot instead of minimax
                # random_move = execute_random_move('white')
                # if random_move:
                #     constants.valid_moves = check_valid_moves(constants.selection, constants.turn_step,
                #                                                constants.white_options, constants.black_options)
                #     execute_move(random_move, 'white', move)

                    print('Eval:' + str(evaluate_material()))

            # Black AI (minimax search, 4 plies deep)
            elif constants.turn_step > 1 and constants.black_is_ai:
                # print(get_all_valid_moves('black'))
                best = get_minimax_move("black", depth=4)
                if best:
                    piece_index, move_to = best
                    constants.selection = piece_index
                    execute_move(move_to, "black", move)

                # Alternative: random-move bot instead of minimax
                # random_move = execute_random_move('black')
                # if random_move:
                #     constants.valid_moves = check_valid_moves(constants.selection, constants.turn_step,
                #                                                constants.white_options, constants.black_options)
                #     execute_move(random_move, 'black', move)

                    print('Eval:' + str(evaluate_material()))
                    # black's move completes a full move pair
                    move = move + 1
                    constants.counter += 1

    # ---- If it's an AI's turn, start the delay timer ----
    if ai_move_timer == 0 and not constants.game_over:
        if constants.turn_step == 0 and constants.white_is_ai:
            ai_move_timer = 30  # 0.5 second delay at 60fps
        elif constants.turn_step == 2 and constants.black_is_ai:
            ai_move_timer = 30  # 0.5 second delay at 60fps

    # ---- Event handling (keyboard / mouse / window close) ----
    for event in pygame.event.get():
        # R key flips the board
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                constants.rotate_board = not constants.rotate_board

        if event.type == pygame.QUIT:
            run = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not constants.game_over:
            # Handle rotate button
            if rotate_button_rect.collidepoint(event.pos):
                constants.rotate_board = not constants.rotate_board
                continue

            # Handle AI toggle buttons
            if white_ai_rect.collidepoint(event.pos):
                constants.white_is_ai = not constants.white_is_ai
                continue

            if black_ai_rect.collidepoint(event.pos):
                constants.black_is_ai = not constants.black_is_ai
                continue

            # Convert the pixel position of the click to a board square
            x = event.pos[0] // SQUARE_SIZE
            y = event.pos[1] // SQUARE_SIZE

            if constants.rotate_board:
                x = BOARD_SIZE - 1 - x
                y = BOARD_SIZE - 1 - y

            click_coords = (x, y)

            # White's turn (only if human)
            if constants.turn_step <= 1 and not constants.white_is_ai:
                # Try to select a piece
                handle_piece_selection(click_coords, 'white')

                # Try to execute a move
                if click_coords in constants.valid_moves and constants.selection != 100:
                    execute_move(click_coords, 'white', move)

            # Black's turn (only if human)
            if constants.turn_step > 1 and not constants.black_is_ai:
                # Try to select a piece
                handle_piece_selection(click_coords, 'black')

                # Try to execute a move
                if click_coords in constants.valid_moves and constants.selection != 100:
                    execute_move(click_coords, 'black', move)
                    print('Eval:' + str(evaluate_material()))

                    move = move + 1
                    constants.counter += 1

        # ENTER restarts after the game ends
        if event.type == pygame.KEYDOWN and constants.game_over:
            if event.key == pygame.K_RETURN:
                reset_game()

    # ---- Game over banner ----
    if constants.winner != '':
        constants.game_over = True
        draw_game_over()

    pygame.display.flip()

pygame.quit()
