# Importing Modules
import pygame
from constants import *
from GUI import *
from logic import *
import constants

# Initialising pygame module
pygame.init()

font = pygame.font.Font('freesansbold.ttf', 20)
medium_font = pygame.font.Font('freesansbold.ttf', 40)
big_font = pygame.font.Font('freesansbold.ttf', 50)

pygame.display.set_caption('Chess Game')

# main game loop
constants.black_options = check_options(constants.black_pieces, constants.black_locations, 'black')
constants.white_options = check_options(constants.white_pieces, constants.white_locations, 'white')
run = True

move = 1
ai_move_timer = 0  # Timer for AI move delay

while run:
    timer.tick(fps)
    if constants.check_pawn_promot[0]:
        screen.fill('dark gray')
        draw_board(constants.turn_step) 
        draw_pieces()
        draw_promotion_menu()
    
    screen.fill('dark gray')
    draw_board(constants.turn_step)
    draw_coordinates() 
    if constants.selection != 100:
        constants.valid_moves = check_valid_moves(constants.selection, constants.turn_step, 
                                                   constants.white_options, constants.black_options)
        draw_valid(constants.valid_moves)
    draw_selection(constants.turn_step)
    draw_check(constants.turn_step)
    draw_pieces()
    draw_captured()
    rotate_button_rect = draw_rotate_button()
    white_ai_rect, black_ai_rect = draw_ai_toggles()

    # RANDOM MOVE AI move execution with delay
    if ai_move_timer > 0:
        ai_move_timer -= 1
        if ai_move_timer == 0:

            # Execute the queued AI move

            # # SMART MOVE AI move execution with delay
            # if constants.turn_step == 0 and constants.white_is_ai:
            #     piece_index, move_to = get_llm_move("white")
            #     if piece_index is not None:
            #         constants.selection = piece_index
            #         execute_move(move_to, "white", move)

            # elif constants.turn_step == 2 and constants.black_is_ai:
            #     piece_index, move_to = get_llm_move("black")
            #     if piece_index is not None:
            #         constants.selection = piece_index
            #         execute_move(move_to, "black", move)
            #         move += 1


            # RANDOM MOVE AI move execution with delay
            if constants.turn_step <= 1 and constants.white_is_ai:
                # print(get_all_valid_moves('white'))
                random_move = execute_random_move('white')
                if random_move:
                    constants.valid_moves = check_valid_moves(constants.selection, constants.turn_step,
                                                               constants.white_options, constants.black_options)
                    execute_move(random_move, 'white', move)
            elif constants.turn_step > 1 and constants.black_is_ai:
                # print(get_all_valid_moves('black'))
                best = get_minimax_move("black", depth=3)
                if best:
                    piece_index, move_to = best
                    constants.selection = piece_index
                    execute_move(move_to, "black", move)

                # random_move = execute_random_move('black')
                # if random_move:
                #     constants.valid_moves = check_valid_moves(constants.selection, constants.turn_step,
                #                                                constants.white_options, constants.black_options)
                #     execute_move(random_move, 'black', move)
                #     print(evaluate_material())
                    print('Eval:' + str(evaluate_material()))
                    move = move + 1
                    constants.counter += 1
    
    # Check if it's AI's turn and queue a move
    if ai_move_timer == 0 and not constants.game_over:
        if constants.turn_step == 0 and constants.white_is_ai:
            ai_move_timer = 30  # 0.5 second delay at 60fps
        elif constants.turn_step == 2 and constants.black_is_ai:
            ai_move_timer = 30  # 0.5 second delay at 60fps
    
    # event handling
    for event in pygame.event.get():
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

        if event.type == pygame.KEYDOWN and constants.game_over:
            if event.key == pygame.K_RETURN:
                reset_game()

    if constants.winner != '':
        constants.game_over = True
        draw_game_over()

    pygame.display.flip()

pygame.quit()