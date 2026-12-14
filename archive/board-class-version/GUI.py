# GUI.py — all drawing functions.
# Takes a Board instance + UI state dict — no global game state needed.

import pygame
from constants import *
from board import BOARD_SIZE, NUM_TO_LETT


def _draw_coords(board_pos, rotate):
    x, y = board_pos
    if rotate:
        x = BOARD_SIZE - 1 - x
        y = BOARD_SIZE - 1 - y
    return x * SQUARE_SIZE, y * SQUARE_SIZE


def draw_board(ui):
    rotate = ui['rotate']
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            color = 'beige' if (row + col) % 2 == 0 else 'olivedrab'
            dc = (BOARD_SIZE - 1 - col) if rotate else col
            dr = (BOARD_SIZE - 1 - row) if rotate else row
            pygame.draw.rect(screen, color,
                             (dc * SQUARE_SIZE, dr * SQUARE_SIZE,
                              SQUARE_SIZE, SQUARE_SIZE))

    pygame.draw.rect(screen, 'dimgray',  [0, BOARD_PIXELS, WIDTH, 100])
    pygame.draw.rect(screen, 'dodgerblue', [0, BOARD_PIXELS, WIDTH, 100], 5)
    pygame.draw.rect(screen, 'dimgray',  [BOARD_PIXELS, 0, 200, HEIGHT])
    pygame.draw.rect(screen, 'dodgerblue', [BOARD_PIXELS, 0, 200, HEIGHT], 5)
    pygame.draw.rect(screen, 'dodgerblue', [BOARD_PIXELS, 256, 200, 300], 5)

    status = [
        'White: Select a Piece!',
        'White: Select Destination!',
        'Black: Select a Piece!',
        'Black: Select Destination!',
    ]
    screen.blit(medium_font.render(status[ui['turn_step']], True, 'darkgrey'),
                (20, BOARD_PIXELS + 20))


def _shade_circle(board_pos, color, alpha, inset, rotate):
    size = SQUARE_SIZE - inset * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    r = size // 2
    pygame.draw.circle(surf, (*color, alpha), (r, r), r)
    x, y = _draw_coords(board_pos, rotate)
    screen.blit(surf, (x + inset, y + inset))


def _shade_square(board_pos, color, alpha, inset, rotate):
    surf = pygame.Surface((SQUARE_SIZE - inset*2, SQUARE_SIZE - inset*2), pygame.SRCALPHA)
    surf.fill((*color, alpha))
    x, y = _draw_coords(board_pos, rotate)
    screen.blit(surf, (x + inset, y + inset))


def draw_valid(moves, rotate):
    for move in moves:
        _shade_circle(move, (0, 0, 0), 90, 20, rotate)


def draw_selection(board, ui):
    sel = ui['selection']
    if sel == 100:
        return
    turn = ui['turn_step']
    if turn < 2:
        pos   = board.white_locations[sel]
        color = (157, 135, 101)
    else:
        pos   = board.black_locations[sel]
        color = (207, 185, 151)
    _shade_square(pos, color, 80, 0, ui['rotate'])


def draw_pieces(board, rotate):
    for i, piece in enumerate(board.white_pieces):
        img = WHITE_IMAGES[piece]
        x, y = _draw_coords(board.white_locations[i], rotate)
        x += (SQUARE_SIZE - img.get_width())  // 2
        y += (SQUARE_SIZE - img.get_height()) // 2
        screen.blit(img, (x, y))

    for i, piece in enumerate(board.black_pieces):
        img = BLACK_IMAGES[piece]
        x, y = _draw_coords(board.black_locations[i], rotate)
        x += (SQUARE_SIZE - img.get_width())  // 2
        y += (SQUARE_SIZE - img.get_height()) // 2
        screen.blit(img, (x, y))


def draw_captured(board, rotate):
    # White captured (black pieces taken by white) — bottom panel when normal
    for i, piece in enumerate(board.captured_white):
        col, row = i // 9, i % 9
        if col < 3:
            py = (5 + 27 * row) if rotate else (782 - 27 * row)
            screen.blit(SMALL_WHITE[piece], (BOARD_PIXELS + 10 + 25 * col, py))

    for i, piece in enumerate(board.captured_black):
        col, row = i // 9, i % 9
        if col < 3:
            py = (782 - 27 * row) if rotate else (5 + 27 * row)
            screen.blit(SMALL_BLACK[piece], (BOARD_PIXELS + 10 + 25 * col, py))


def draw_check(board, ui):
    turn = ui['turn_step']
    rotate = ui['rotate']
    color = 'white' if turn < 2 else 'black'
    if board.king_in_check(color):
        pieces = board.white_pieces if color == 'white' else board.black_pieces
        locs   = board.white_locations if color == 'white' else board.black_locations
        if 'king' in pieces:
            kp = locs[pieces.index('king')]
            x, y = _draw_coords(kp, rotate)
            pygame.draw.rect(screen, 'dark red',
                             [x, y, SQUARE_SIZE, SQUARE_SIZE], SQUARE_SIZE // 2)


def draw_game_over(board):
    pygame.draw.rect(screen, 'black', [200, 200, 400, 70])
    screen.blit(font.render(f'{board.winner} won the game!', True, 'white'), (210, 210))
    screen.blit(font.render('Press ENTER to Restart!',       True, 'white'), (210, 240))


def draw_coordinates(rotate):
    cf = pygame.font.Font('freesansbold.ttf', 15)
    for col in range(BOARD_SIZE):
        letter = NUM_TO_LETT[col]
        dc = (BOARD_SIZE - 1 - col) if rotate else col
        is_light = (col + BOARD_SIZE - 1) % 2 == 0
        tc = ('lightgray' if is_light else 'dimgray') if rotate else \
             ('dimgray'   if is_light else 'lightgray')
        t = cf.render(letter, True, tc)
        x = dc * SQUARE_SIZE + SQUARE_SIZE - t.get_width() - 3
        y = (BOARD_SIZE - 1) * SQUARE_SIZE + SQUARE_SIZE - t.get_height() - 3
        screen.blit(t, (x, y))

    for row in range(BOARD_SIZE):
        dr = (BOARD_SIZE - 1 - row) if rotate else row
        is_light = (row) % 2 == 0
        tc = ('lightgray' if is_light else 'dimgray') if rotate else \
             ('dimgray'   if is_light else 'lightgray')
        t = cf.render(str(row + 1), True, tc)
        screen.blit(t, (3, dr * SQUARE_SIZE + 3))


def draw_rotate_button():
    rect = pygame.Rect(BOARD_PIXELS + 20, HEIGHT - 80, 160, 40)
    pygame.draw.rect(screen, 'slategray', rect, border_radius=8)
    pygame.draw.rect(screen, 'dodgerblue', rect, 3, border_radius=8)
    t = font.render('Rotate Board', True, 'white')
    screen.blit(t, (rect.centerx - t.get_width()//2, rect.centery - t.get_height()//2))
    return rect


def draw_ai_toggles(white_ai, black_ai):
    bf = pygame.font.Font('freesansbold.ttf', 16)

    wr = pygame.Rect(BOARD_PIXELS - 165, HEIGHT - 90, 160, 30)
    pygame.draw.rect(screen, 'green' if white_ai else 'slategray', wr, border_radius=5)
    pygame.draw.rect(screen, 'dodgerblue', wr, 2, border_radius=5)
    wt = bf.render('White: AI' if white_ai else 'White: Human', True, 'white')
    screen.blit(wt, (wr.centerx - wt.get_width()//2, wr.centery - wt.get_height()//2))

    br = pygame.Rect(BOARD_PIXELS - 165, HEIGHT - 55, 160, 30)
    pygame.draw.rect(screen, 'green' if black_ai else 'slategray', br, border_radius=5)
    pygame.draw.rect(screen, 'dodgerblue', br, 2, border_radius=5)
    bt = bf.render('Black: AI' if black_ai else 'Black: Human', True, 'white')
    screen.blit(bt, (br.centerx - bt.get_width()//2, br.centery - bt.get_height()//2))

    return wr, br
