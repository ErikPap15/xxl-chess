"""
GUI.py -- everything that is drawn on screen.

Window layout (pixels): the 14x14 board in the top-left
(14 * 58 = 812 px square), a 200 px side panel on the right with the
captured pieces and the "Rotate Board" button, and a 100 px status bar
along the bottom with the turn prompt and the White/Black AI toggles.

When constants.rotate_board is True the board is drawn upside down
(Black at the bottom); draw_coords() handles that conversion for every
drawing function.
"""

# Importing Modules
import pygame
from constants import *
from logic import *
import constants

def draw_coords(board_pos):
    """Board square (col, row) -> top-left pixel of that square on screen,
    taking board rotation into account."""
    x, y = board_pos
    if constants.rotate_board:
        x = BOARD_SIZE - 1 - x
        y = BOARD_SIZE - 1 - y
    return x * SQUARE_SIZE, y * SQUARE_SIZE

def draw_board(turn_step):
    """Draw the checkered board, side panel, bottom bar and turn prompt."""
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            color = 'beige' if (row + col) % 2 == 0 else 'olivedrab'
            if constants.rotate_board:
                draw_col = BOARD_SIZE - 1 - col
                draw_row = BOARD_SIZE - 1 - row
            else:
                draw_col = col
                draw_row = row

            pygame.draw.rect(
                screen,
                color,
                (draw_col * SQUARE_SIZE, draw_row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
)
            
    draw_promotion_zone()

    # bottom info bar
    pygame.draw.rect(screen, 'dimgray', [0, BOARD_PIXELS, WIDTH, 100])
    pygame.draw.rect(screen, 'dodgerblue', [0, BOARD_PIXELS, WIDTH, 100], 5)

    # side panel
    pygame.draw.rect(screen, 'dimgray', [BOARD_PIXELS, 0, 200, HEIGHT])
    pygame.draw.rect(screen, 'dodgerblue', [BOARD_PIXELS, 0, 200, HEIGHT], 5)
    pygame.draw.rect(screen, 'dodgerblue', [BOARD_PIXELS, 256, 200, 300], 5)

    status_text = [
        'White: Select a Piece to Move!',
        'White: Select a Destination!',
        'Black: Select a Piece to Move!',
        'Black: Select a Destination!'
    ]
    screen.blit(medium_font.render(status_text[constants.turn_step], True, 'darkgrey'),
                (20, BOARD_PIXELS + 20))

def draw_promotion_zone():
    """Mark the exact middle of the board (the boundary between the two
    promotion rows) with a bold line. Since the board is symmetric under
    rotation, this line sits at the same screen y regardless of
    rotate_board, so no rotation handling is needed here."""
    mid_y = BOARD_PIXELS // 2
    pygame.draw.line(screen, 'black', (0, mid_y), (BOARD_PIXELS, mid_y), 2)


# helper function to draw valid moves on screen
def shade_square_soft(board_pos, color, alpha, inset=8):
    """Draw a semi-transparent square over a board square (selection)."""
    shade = pygame.Surface(
        (SQUARE_SIZE - inset * 2, SQUARE_SIZE - inset * 2),
        pygame.SRCALPHA
    )
    shade.fill((*color, alpha))

    x, y = draw_coords(board_pos)
    screen.blit(
        shade,
        (x + inset, y + inset)
    )

def shade_circle_soft(board_pos, color, alpha, inset=10):
    """Draw a semi-transparent dot on a board square (valid-move marker)."""
    size = SQUARE_SIZE - inset * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    radius = size // 2
    pygame.draw.circle(
        surf,
        (*color, alpha),
        (radius, radius),
        radius
    )

    x, y = draw_coords(board_pos)
    screen.blit(
        surf,
        (x + inset, y + inset)
    )

def center_piece(img, board_pos):
    """Pixel position that centres `img` inside a board square."""
    x, y = draw_coords(board_pos)
    x += (SQUARE_SIZE - img.get_width()) // 2
    y += (SQUARE_SIZE - img.get_height()) // 2
    return x, y

def draw_pieces():
    """Draw every white and black piece at its current location."""
    for i in range(len(constants.white_pieces)):
        index = piece_list.index(constants.white_pieces[i])
        img = white_images[index]
        pos = center_piece(img, constants.white_locations[i])
        screen.blit(img, pos)

    for i in range(len(constants.black_pieces)):
        index = piece_list.index(constants.black_pieces[i])
        img = black_images[index]
        pos = center_piece(img, constants.black_locations[i])
        screen.blit(img, pos)

def draw_selection(turn_step):
    """Highlight the square of the currently selected piece."""
    if constants.selection == 100:
        return

    if constants.turn_step < 2:
        pos = constants.white_locations[constants.selection]
        color = (207-50, 185-50, 151-50)
    else:
        pos = constants.black_locations[constants.selection]
        color = (207, 185, 151)

    shade_square_soft(
        pos,
        color=color,
        alpha=80,
        inset=0
    )

# draw valid moves on screen
def draw_valid(moves):
    for move in moves:
        shade_circle_soft(
            move,
            color=(0, 0, 0),
            alpha=90,
            inset=20
        )

# draw captured pieces on side of screen
def draw_captured():
    """Show captured pieces in the side panel, in up to 3 columns of 9.
    Each side's captures are drawn near that side's end of the board."""
    if constants.rotate_board:
        # When rotated (black's view), show white captures at top, black captures at bottom
        for i in range(len(constants.captured_pieces_white)):
            captured_piece = constants.captured_pieces_white[i]
            index = piece_list.index(captured_piece)
            
            col = i // 9  # 0, 1, or 2
            row = i % 9   # 0 to 8
            
            if col < 3:  # only show first 3 columns (27 pieces max)
                screen.blit(small_black_images[index], (BOARD_PIXELS + 10 + 25 * col, 782 - 27 * row))
        
        for i in range(len(constants.captured_pieces_black)):
            captured_piece = constants.captured_pieces_black[i]
            index = piece_list.index(captured_piece)
            
            col = i // 9  # 0, 1, or 2
            row = i % 9   # 0 to 8
            
            if col < 3:  # only show first 3 columns (27 pieces max)
                screen.blit(small_white_images[index], (BOARD_PIXELS + 10 + 25 * col, 5 + 27 * row))
    else:
        # Normal view (white's view), show white captures at top, black captures at bottom
        for i in range(len(constants.captured_pieces_white)):
            captured_piece = constants.captured_pieces_white[i]
            index = piece_list.index(captured_piece)
            
            col = i // 9  # 0, 1, or 2
            row = i % 9   # 0 to 8
            
            if col < 3:  # only show first 3 columns (27 pieces max)
                screen.blit(small_black_images[index], (BOARD_PIXELS + 10 + 25 * col, 5 + 27 * row))
        
        for i in range(len(constants.captured_pieces_black)):
            captured_piece = constants.captured_pieces_black[i]
            index = piece_list.index(captured_piece)
            
            col = i // 9  # 0, 1, or 2
            row = i % 9   # 0 to 8
            
            if col < 3:  # only show first 3 columns (27 pieces max)
                screen.blit(small_white_images[index], (BOARD_PIXELS + 10 + 25 * col, 782 - 27 * row))


def draw_promotion_menu():
    """Promotion choice box. Only 'queen' is offered for now (promotion is
    automatic), so this is a placeholder for future piece choices."""
    pygame.draw.rect(screen, 'gray', [200, 200, 400, 200])
    pygame.draw.rect(screen, 'gold', [200, 200, 400, 200], 4)

    choices = ['queen']

    for i, choice in enumerate(choices):
        rect = pygame.Rect(200, 230 + i * 40, 400, 40)
        pygame.draw.rect(screen, 'light gray', rect)
        text = medium_font.render(choice.upper(), True, 'black')
        screen.blit(text, (rect.x + 120, rect.y + 5))

# draw a flashing square around king if in check
def draw_check(turn_step):
    """Draw a dark-red square under the king of the side to move if it is
    in check."""
    if constants.turn_step < 2:
        if 'king' in constants.white_pieces:
            king_index = constants.white_pieces.index('king')
            king_location = constants.white_locations[king_index]
            for i in range(len(check_options(constants.black_pieces, constants.black_locations, 'black'))):
                if king_location in check_options(constants.black_pieces, constants.black_locations, 'black')[i]:
                    # if constants.counter < 15:
                        x, y = draw_coords(king_location)
                        pygame.draw.rect(
                            screen,
                            'dark red',
                            [x, y, SQUARE_SIZE, SQUARE_SIZE],
                            SQUARE_SIZE // 2
                        )
    else:
        if 'king' in constants.black_pieces:
            king_index = constants.black_pieces.index('king')
            king_location = constants.black_locations[king_index]
            for i in range(len(check_options(constants.white_pieces, constants.white_locations, 'white'))):
                if king_location in check_options(constants.white_pieces, constants.white_locations, 'white')[i]:
                    # if constants.counter < 15:
                        x, y = draw_coords(king_location)
                        pygame.draw.rect(
                            screen,
                            'dark red',
                            [x, y, SQUARE_SIZE, SQUARE_SIZE],
                            SQUARE_SIZE // 2
                        )


def draw_game_over():
    """Banner announcing the winner."""
    pygame.draw.rect(screen, 'black', [200, 200, 400, 70])
    screen.blit(font.render(
        f'{constants.winner} won the game!', True, 'white'), (210, 210))
    screen.blit(font.render(f'Press ENTER to Restart!',
                            True, 'white'), (210, 240))

def draw_rotate_button():
    """Draw the 'Rotate Board' button; returns its Rect for click testing."""
    button_rect = pygame.Rect(BOARD_PIXELS + 20, HEIGHT - 80, 160, 40)

    pygame.draw.rect(screen, 'slategray', button_rect, border_radius=8)
    pygame.draw.rect(screen, 'dodgerblue', button_rect, 3, border_radius=8)

    text = font.render('Rotate Board', True, 'white')
    screen.blit(
        text,
        (
            button_rect.centerx - text.get_width() // 2,
            button_rect.centery - text.get_height() // 2
        )
    )

    return button_rect

def draw_coordinates():
    """Draw file letters along the bottom edge and rank numbers along the
    left edge, in a colour that contrasts with each square."""
    coord_font = pygame.font.Font('freesansbold.ttf', 15)
    
    # Draw file letters (a-n) - always at bottom of screen
    for col in range(BOARD_SIZE):
        letter = num_to_lett[col]
        
        if constants.rotate_board:
            draw_col = BOARD_SIZE - 1 - col

            # Check if square is light or dark to choose contrasting color
            is_light = (col + (BOARD_SIZE - 1)) % 2 == 0
            text_color = 'lightgray' if is_light else 'dimgray'
        else:
            draw_col = col

            # Check if square is light or dark to choose contrasting color
            is_light = (col + (BOARD_SIZE - 1)) % 2 == 0
            text_color = 'dimgray' if is_light else 'lightgray'
        
        # Always draw at bottom row (visual bottom of screen)
        bottom_row = BOARD_SIZE - 1
        
        text = coord_font.render(letter, True, text_color)
        x = draw_col * SQUARE_SIZE + SQUARE_SIZE - text.get_width() - 3
        y = bottom_row * SQUARE_SIZE + SQUARE_SIZE - text.get_height() - 3
        screen.blit(text, (x, y))
    
    # Draw rank numbers (1-14) on upper left corner of left side squares
    for row in range(BOARD_SIZE):
        if constants.rotate_board:
            draw_row = BOARD_SIZE - 1 - row
            display_number = str(row + 1)  # row 0 (drawn at bottom) = "1", row 13 (drawn at top) = "14"

            # Check if square is light or dark to choose contrasting color
            is_light = (0 + row) % 2 == 0
            text_color = 'lightgray' if is_light else 'dimgray'
        else:
            draw_row = row
            display_number = str(row + 1)  # row 0 (drawn at top) = "1", row 13 (drawn at bottom) = "14"

            # Check if square is light or dark to choose contrasting color
            is_light = (0 + row) % 2 == 0
            text_color = 'dimgray' if is_light else 'lightgray'
        
        
        text = coord_font.render(display_number, True, text_color)
        x = 3
        y = draw_row * SQUARE_SIZE + 3
        screen.blit(text, (x, y))

def draw_ai_toggles():
    """Draw buttons to toggle AI for white and black; returns both Rects
    so main.py can detect clicks on them."""
    button_font = pygame.font.Font('freesansbold.ttf', 16)
    
    # White AI toggle button
    white_ai_rect = pygame.Rect(BOARD_PIXELS - 165, HEIGHT - 90, 160, 30)
    white_color = 'green' if constants.white_is_ai else 'slategray'
    pygame.draw.rect(screen, white_color, white_ai_rect, border_radius=5)
    pygame.draw.rect(screen, 'dodgerblue', white_ai_rect, 2, border_radius=5)
    
    white_text = 'White: AI' if constants.white_is_ai else 'White: Human'
    text = button_font.render(white_text, True, 'white')
    screen.blit(text, (white_ai_rect.centerx - text.get_width() // 2,
                       white_ai_rect.centery - text.get_height() // 2))
    
    # Black AI toggle button
    black_ai_rect = pygame.Rect(BOARD_PIXELS - 165, HEIGHT - 55, 160, 30)
    black_color = 'green' if constants.black_is_ai else 'slategray'
    pygame.draw.rect(screen, black_color, black_ai_rect, border_radius=5)
    pygame.draw.rect(screen, 'dodgerblue', black_ai_rect, 2, border_radius=5)
    
    black_text = 'Black: AI' if constants.black_is_ai else 'Black: Human'
    text = button_font.render(black_text, True, 'white')
    screen.blit(text, (black_ai_rect.centerx - text.get_width() // 2,
                       black_ai_rect.centery - text.get_height() // 2))
    
    return white_ai_rect, black_ai_rect