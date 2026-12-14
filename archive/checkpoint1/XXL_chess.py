# Importing Modules
import pygame

# Initialising pygame module
pygame.init()

BOARD_SIZE = 14          # 14x14 board
SQUARE_SIZE = 58     # size of one square
BOARD_PIXELS = BOARD_SIZE * SQUARE_SIZE
START_COL = 0

# Setting Width and height of the Chess Game screen
WIDTH = BOARD_PIXELS + 200   # extra side panel
HEIGHT = BOARD_PIXELS + 100  # bottom bar

WHITE_PAWN_START = 1
BLACK_PAWN_START = BOARD_SIZE - 2

PIECE_SIZE = SQUARE_SIZE - 0
SMALL_SIZE = 45

PIECE_PATH = r"C:\Users\paper\OneDrive\Υπολογιστής\Chess with Python\Chess_pieces"

promoting = False
promoting_pawn_index = None
promoting_color = None

screen = pygame.display.set_mode([WIDTH, HEIGHT])
pygame.display.set_caption('Chess Game')

font = pygame.font.Font('freesansbold.ttf', 20)
medium_font = pygame.font.Font('freesansbold.ttf', 40)
big_font = pygame.font.Font('freesansbold.ttf', 50)

timer = pygame.time.Clock()
fps = 60

# game variables and images
white_pieces = ['rook', 'knight', 'bishop','bishop','bishop','bishop', 'king', 'queen','bishop','bishop','bishop', 'bishop', 'knight', 'rook',
                'pawn', 'pawn', 'pawn','pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
white_locations = [(START_COL + i, 0) for i in range(BOARD_SIZE)] + \
                  [(START_COL + i, 1) for i in range(BOARD_SIZE)]
black_pieces = ['rook', 'knight', 'bishop','bishop','bishop','bishop', 'king', 'queen', 'bishop','bishop','bishop','bishop', 'knight', 'rook',
                'pawn', 'pawn', 'pawn','pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
black_locations = [(START_COL + i, 13) for i in range(BOARD_SIZE)] + \
                  [(START_COL + i, 12) for i in range(BOARD_SIZE)]

captured_pieces_white = []
captured_pieces_black = []

# 0 - whites turn no selection: 1-whites turn piece selected: 2- black turn no selection, 3 - black turn piece selected
turn_step = 0
selection = 100
valid_moves = []


def load_piece(path, size):
    img = pygame.image.load(path).convert_alpha()
    return pygame.transform.smoothscale(img, size)

white_pawn   = load_piece(f"{PIECE_PATH}/w_P.png", (PIECE_SIZE, PIECE_SIZE))
white_rook   = load_piece(f"{PIECE_PATH}/w_R.png", (PIECE_SIZE, PIECE_SIZE))
white_knight = load_piece(f"{PIECE_PATH}/w_N.png", (PIECE_SIZE, PIECE_SIZE))
white_bishop = load_piece(f"{PIECE_PATH}/w_B.png", (PIECE_SIZE, PIECE_SIZE))
white_queen  = load_piece(f"{PIECE_PATH}/w_Q.png", (PIECE_SIZE, PIECE_SIZE))
white_king   = load_piece(f"{PIECE_PATH}/w_K.png", (PIECE_SIZE, PIECE_SIZE))

black_pawn   = load_piece(f"{PIECE_PATH}/b_P.png", (PIECE_SIZE, PIECE_SIZE))
black_rook   = load_piece(f"{PIECE_PATH}/b_R.png", (PIECE_SIZE, PIECE_SIZE))
black_knight = load_piece(f"{PIECE_PATH}/b_N.png", (PIECE_SIZE, PIECE_SIZE))
black_bishop = load_piece(f"{PIECE_PATH}/b_B.png", (PIECE_SIZE, PIECE_SIZE))
black_queen  = load_piece(f"{PIECE_PATH}/b_Q.png", (PIECE_SIZE, PIECE_SIZE))
black_king   = load_piece(f"{PIECE_PATH}/b_K.png", (PIECE_SIZE, PIECE_SIZE))

white_images = [
    white_pawn, white_queen, white_king,
    white_knight, white_rook, white_bishop
]

black_images = [
    black_pawn, black_queen, black_king,
    black_knight, black_rook, black_bishop
]

small_white_images = [
    pygame.transform.smoothscale(img, (SMALL_SIZE, SMALL_SIZE))
    for img in white_images
]

small_black_images = [
    pygame.transform.smoothscale(img, (SMALL_SIZE, SMALL_SIZE))
    for img in black_images
]


piece_list = ['pawn', 'queen', 'king', 'knight', 'rook', 'bishop']

# check variables/ flashing counter
counter = 0
winner = ''
game_over = False

def draw_board():
    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            color = 'olivedrab' if (row + col) % 2 == 0 else 'beige'
            pygame.draw.rect(
                screen,
                color,
                (col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
            )
            
    # bottom info bar
    pygame.draw.rect(screen, 'gray', [0, BOARD_PIXELS, WIDTH, 100])
    pygame.draw.rect(screen, 'black', [0, BOARD_PIXELS, WIDTH, 100], 5)

    # side panel
    pygame.draw.rect(screen, 'black', [BOARD_PIXELS, 0, 200, HEIGHT], 5)

    status_text = [
        'White: Select a Piece to Move!',
        'White: Select a Destination!',
        'Black: Select a Piece to Move!',
        'Black: Select a Destination!'
    ]
    screen.blit(big_font.render(status_text[turn_step], True, 'black'),
                (20, BOARD_PIXELS + 20))

# helper function to draw valid moves on screen
def shade_square_soft(board_pos, color, alpha, inset=8):
    shade = pygame.Surface(
        (SQUARE_SIZE - inset * 2, SQUARE_SIZE - inset * 2),
        pygame.SRCALPHA
    )
    shade.fill((*color, alpha))

    screen.blit(
        shade,
        (
            board_pos[0] * SQUARE_SIZE + inset,
            board_pos[1] * SQUARE_SIZE + inset
        )
    )

def shade_circle_soft(board_pos, color, alpha, inset=10):
    size = SQUARE_SIZE - inset * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)

    radius = size // 2
    pygame.draw.circle(
        surf,
        (*color, alpha),
        (radius, radius),
        radius
    )

    screen.blit(
        surf,
        (
            board_pos[0] * SQUARE_SIZE + inset,
            board_pos[1] * SQUARE_SIZE + inset
        )
    )

def center_piece(img, board_pos):
    x = board_pos[0] * SQUARE_SIZE + (SQUARE_SIZE - img.get_width()) // 2
    y = board_pos[1] * SQUARE_SIZE + (SQUARE_SIZE - img.get_height()) // 2
    return x, y

def draw_pieces():
    for i in range(len(white_pieces)):
        index = piece_list.index(white_pieces[i])
        img = white_images[index]
        pos = center_piece(img, white_locations[i])
        screen.blit(img, pos)

    for i in range(len(black_pieces)):
        index = piece_list.index(black_pieces[i])
        img = black_images[index]
        pos = center_piece(img, black_locations[i])
        screen.blit(img, pos)

def draw_selection():
    if selection == 100:
        return

    if turn_step < 2:
        pos = white_locations[selection]
        color = (207-50, 185-50, 151-50)
    else:
        pos = black_locations[selection]
        color = (207, 185, 151)

    shade_square_soft(
        pos,
        color=color,
        alpha=80,
        inset=0
    )

# function to check all pieces valid options on board
def check_options(pieces, locations, turn):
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
            moves_list = check_king(location, turn)
        all_moves_list.append(moves_list)
    return all_moves_list


# check king valid moves
def check_king(position, color):
    moves_list = []
    if color == 'white':
        enemies_list = black_locations
        friends_list = white_locations
    else:
        friends_list = black_locations
        enemies_list = white_locations
    # 8 squares to check for kings, they can go one square any direction
    targets = [(1, 0), (1, 1), (1, -1), (-1, 0),
               (-1, 1), (-1, -1), (0, 1), (0, -1)]
    for i in range(8):
        target = (position[0] + targets[i][0], position[1] + targets[i][1])
        if target not in friends_list and 0 <= target[0] < BOARD_SIZE and 0 <= target[1] < BOARD_SIZE:
            moves_list.append(target)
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
    friends_list = white_locations if color == 'white' else black_locations
    enemies_list = black_locations if color == 'white' else white_locations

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
    friends_list = white_locations if color == 'white' else black_locations
    enemies_list = black_locations if color == 'white' else white_locations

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
        enemies = black_locations
        friends = white_locations
    else:
        direction = -1
        start_row = BLACK_PAWN_START
        enemies = white_locations
        friends = black_locations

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


# check valid knight moves
def check_knight(position, color):
    moves_list = []
    if color == 'white':
        enemies_list = black_locations
        friends_list = white_locations
    else:
        friends_list = black_locations
        enemies_list = white_locations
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

def remove_pinned_moves(piece_index, moves, color):
    legal_moves = []

    # select correct lists
    if color == 'white':
        pieces = white_pieces
        locations = white_locations
        enemy_pieces = black_pieces
        enemy_locations = black_locations
    else:
        pieces = black_pieces
        locations = black_locations
        enemy_pieces = white_pieces
        enemy_locations = white_locations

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
def check_valid_moves():
    if turn_step < 2:
        options_list = white_options
        color = 'white'
    else:
        options_list = black_options
        color = 'black'

    raw_moves = options_list[selection]
    return remove_pinned_moves(selection, raw_moves, color)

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
    for i in range(len(captured_pieces_white)):
        captured_piece = captured_pieces_white[i]
        index = piece_list.index(captured_piece)
        screen.blit(small_black_images[index], (BOARD_PIXELS, 5 + 50 * i))
    for i in range(len(captured_pieces_black)):
        captured_piece = captured_pieces_black[i]
        index = piece_list.index(captured_piece)
        screen.blit(small_white_images[index], (BOARD_PIXELS + 100, 5 + 50 * i))


def check_pawn_promotion():
    global promoting, promoting_pawn_index, promoting_color

    for i, piece in enumerate(white_pieces):
        if piece == 'pawn' and white_locations[i][1] == BOARD_SIZE - 7:
            promoting = True
            promoting_pawn_index = i
            promoting_color = 'white'
            return

    for i, piece in enumerate(black_pieces):
        if piece == 'pawn' and black_locations[i][1] == 6:
            promoting = True
            promoting_pawn_index = i
            promoting_color = 'black'
            return

def draw_promotion_menu():
    pygame.draw.rect(screen, 'gray', [200, 200, 400, 200])
    pygame.draw.rect(screen, 'gold', [200, 200, 400, 200], 4)

    choices = ['queen']

    for i, choice in enumerate(choices):
        rect = pygame.Rect(200, 230 + i * 40, 400, 40)
        pygame.draw.rect(screen, 'light gray', rect)
        text = medium_font.render(choice.upper(), True, 'black')
        screen.blit(text, (rect.x + 120, rect.y + 5))

# draw a flashing square around king if in check
def draw_check():
    if turn_step < 2:
        if 'king' in white_pieces:
            king_index = white_pieces.index('king')
            king_location = white_locations[king_index]
            for i in range(len(black_options)):
                if king_location in black_options[i]:
                    if counter < 15:
                        pygame.draw.rect(screen, 'dark red', [white_locations[king_index][0] * SQUARE_SIZE + 1,
                                                              white_locations[king_index][1] * SQUARE_SIZE + 1, SQUARE_SIZE, SQUARE_SIZE], 5)
    else:
        if 'king' in black_pieces:
            king_index = black_pieces.index('king')
            king_location = black_locations[king_index]
            for i in range(len(white_options)):
                if king_location in white_options[i]:
                    if counter < 15:
                        pygame.draw.rect(screen, 'dark blue', [black_locations[king_index][0] * SQUARE_SIZE + 1,
                                                               black_locations[king_index][1] * SQUARE_SIZE + 1, SQUARE_SIZE, SQUARE_SIZE], 5)


def draw_game_over():
    pygame.draw.rect(screen, 'black', [200, 200, 400, 70])
    screen.blit(font.render(
        f'{winner} won the game!', True, 'white'), (210, 210))
    screen.blit(font.render(f'Press ENTER to Restart!',
                            True, 'white'), (210, 240))

def is_checkmate(color):
    if color == 'white':
        pieces = white_pieces
        locations = white_locations
        enemy_pieces = black_pieces
        enemy_locations = black_locations
        options = check_options(pieces, locations, 'white')
    else:
        pieces = black_pieces
        locations = black_locations
        enemy_pieces = white_pieces
        enemy_locations = white_locations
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


# main game loop
black_options = check_options(black_pieces, black_locations, 'black')
white_options = check_options(white_pieces, white_locations, 'white')
run = True
while run:
    timer.tick(fps)
    if promoting:
        screen.fill('dark gray')
        draw_board()
        draw_pieces()
        draw_promotion_menu()
    
    if counter < 30:
        counter += 1
    else:
        counter = 0
    screen.fill('dark gray')
    draw_board()
    if selection != 100:
            valid_moves = check_valid_moves()
            draw_valid(valid_moves)
    draw_selection()
    draw_pieces()
    draw_captured()
    draw_check()
    
    # event handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not game_over:
            x_coord = event.pos[0] // SQUARE_SIZE
            y_coord = event.pos[1] // SQUARE_SIZE
            click_coords = (x_coord, y_coord)
            if promoting:
                choices = ['queen', 'rook', 'bishop', 'knight']
                menu_x, menu_y = 200, 200
                option_height = 40

                for i, piece in enumerate(choices):
                    rect = pygame.Rect(menu_x, menu_y + 30 + i * option_height, 400, option_height)

                    if rect.collidepoint(event.pos):
                        if promoting_color == 'white':
                            white_pieces[promoting_pawn_index] = piece
                            turn_step = 2
                        else:
                            black_pieces[promoting_pawn_index] = piece
                            turn_step = 0

                        # reset promotion state
                        promoting = False
                        promoting_pawn_index = None
                        promoting_color = None

                        # recalc legal moves
                        white_options = check_options(white_pieces, white_locations, 'white')
                        black_options = check_options(black_pieces, black_locations, 'black')

                        break

                continue

            if turn_step <= 1:
                if event.pos[0] > BOARD_PIXELS and event.pos[1] > BOARD_PIXELS:
                    winner = 'black'
                if click_coords in white_locations:
                    selection = white_locations.index(click_coords)
                    if turn_step == 0:
                        turn_step = 1
                if click_coords in valid_moves and selection != 100:
                    white_locations[selection] = click_coords
                    if click_coords in black_locations:
                        black_piece = black_locations.index(click_coords)
                        captured_pieces_white.append(black_pieces[black_piece])
                        if black_pieces[black_piece] == 'king':
                            winner = 'white'
                        black_pieces.pop(black_piece)
                        black_locations.pop(black_piece)
                    black_options = check_options(
                        black_pieces, black_locations, 'black')
                    white_options = check_options(
                        white_pieces, white_locations, 'white')
                    check_pawn_promotion()
                    turn_step = 2
                    selection = 100
                    valid_moves = []
                    if is_checkmate('black'):
                        winner = 'white'
                        game_over = True

            if turn_step > 1:
                if click_coords == (BOARD_PIXELS, BOARD_PIXELS) or click_coords == (BOARD_PIXELS+1, BOARD_PIXELS):
                    winner = 'white'
                if click_coords in black_locations:
                    selection = black_locations.index(click_coords)
                    if turn_step == 2:
                        turn_step = 3
                if click_coords in valid_moves and selection != 100:
                    black_locations[selection] = click_coords
                    if click_coords in white_locations:
                        white_piece = white_locations.index(click_coords)
                        captured_pieces_black.append(white_pieces[white_piece])
                        if white_pieces[white_piece] == 'king':
                            winner = 'black'
                        white_pieces.pop(white_piece)
                        white_locations.pop(white_piece)
                    black_options = check_options(
                        black_pieces, black_locations, 'black')
                    white_options = check_options(
                        white_pieces, white_locations, 'white')
                    check_pawn_promotion()
                    turn_step = 0
                    selection = 100
                    valid_moves = []
                    if is_checkmate('white'):
                        winner = 'black'
                        game_over = True

        if event.type == pygame.KEYDOWN and game_over:
            if event.key == pygame.K_RETURN:
                game_over = False
                winner = ''
                white_pieces = ['rook', 'knight', 'bishop','bishop','bishop','bishop', 'king', 'queen','bishop','bishop','bishop', 'bishop', 'knight', 'rook',
                                'pawn', 'pawn', 'pawn','pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
                white_locations = [(START_COL + i, 0) for i in range(BOARD_SIZE)] + \
                                  [(START_COL + i, 1) for i in range(BOARD_SIZE)]
                black_pieces = ['rook', 'knight', 'bishop','bishop','bishop','bishop', 'king', 'queen', 'bishop','bishop','bishop','bishop', 'knight', 'rook',
                                'pawn', 'pawn', 'pawn','pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn', 'pawn']
                black_locations = [(START_COL + i, 13) for i in range(BOARD_SIZE)] + \
                                  [(START_COL + i, 12) for i in range(BOARD_SIZE)]
                captured_pieces_white = []
                captured_pieces_black = []
                turn_step = 0
                selection = 100
                valid_moves = []
                black_options = check_options(
                    black_pieces, black_locations, 'black')
                white_options = check_options(
                    white_pieces, white_locations, 'white')



    if winner != '':
        game_over = True
        draw_game_over()

    if promoting:
        draw_promotion_menu()

    pygame.display.flip()

pygame.quit()