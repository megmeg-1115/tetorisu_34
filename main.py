import pygame
import random
import sys

# ----- Basic config -----
CELL = 32
COLS, ROWS = 10, 20
SIDE = 180
WIDTH = COLS * CELL + SIDE
HEIGHT = ROWS * CELL
FPS = 60

# gravity (smaller = faster)
GRAVITY_START = 30
GRAVITY_MIN = 5

# Pastel water-blue theme
BG_COLOR = (230, 244, 255)   # 背景：淡い水色
GRID_COLOR = (210, 230, 245) # グリッド：さらに淡い水色
TEXT_COLOR = (40, 50, 70)

COLORS = {
    'I': (138, 235, 252),
    'O': (250, 224, 120),
    'T': (200, 170, 255),
    'S': (160, 235, 170),
    'Z': (255, 170, 170),
    'J': (170, 200, 255),
    'L': (255, 205, 160)
}

SHAPES = {
    'I': [[0,0,0,0],[1,1,1,1],[0,0,0,0],[0,0,0,0]],
    'O': [[1,1],[1,1]],
    'T': [[0,1,0],[1,1,1],[0,0,0]],
    'S': [[0,1,1],[1,1,0],[0,0,0]],
    'Z': [[1,1,0],[0,1,1],[0,0,0]],
    'J': [[1,0,0],[1,1,1],[0,0,0]],
    'L': [[0,0,1],[1,1,1],[0,0,0]],
}

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("TETRIS")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 22)     # 少し小さく
bigfont = pygame.font.SysFont(None, 34)  # タイトルも少し小さく

def rotate(shape):
    return [list(row)[::-1] for row in zip(*shape)]

def create_bag():
    bag = list(SHAPES.keys())
    random.shuffle(bag)
    return bag

class Piece:
    def __init__(self, kind):
        self.kind = kind
        self.shape = [row[:] for row in SHAPES[kind]]
        self.x = COLS // 2 - len(self.shape[0]) // 2
        self.y = -self.top_offset()

    def top_offset(self):
        for i, row in enumerate(self.shape):
            if any(row):
                return i
        return 0

    def cells(self):
        for r, row in enumerate(self.shape):
            for c, v in enumerate(row):
                if v:
                    yield self.x + c, self.y + r

def empty_board():
    return [[None for _ in range(COLS)] for _ in range(ROWS)]

def valid(board, piece):
    for x, y in piece.cells():
        if x < 0 or x >= COLS or y >= ROWS:
            return False
        if y >= 0 and board[y][x] is not None:
            return False
    return True

def lock_piece(board, piece):
    for x, y in piece.cells():
        if y >= 0:
            board[y][x] = piece.kind

def clear_lines(board):
    new_rows = [row for row in board if any(cell is None for cell in row)]
    cleared = ROWS - len(new_rows)
    while len(new_rows) < ROWS:
        new_rows.insert(0, [None for _ in range(COLS)])
    return new_rows, cleared

def draw_board(board):
    screen.fill(BG_COLOR)
    for r in range(ROWS):
        for c in range(COLS):
            rect = pygame.Rect(c*CELL, r*CELL, CELL, CELL)
            pygame.draw.rect(screen, GRID_COLOR, rect, 1)
            cell = board[r][c]
            if cell is not None:
                color = COLORS[cell]
                pygame.draw.rect(screen, color, rect.inflate(-2, -2), border_radius=6)

def draw_piece(piece):
    for x, y in piece.cells():
        if y >= 0:
            rect = pygame.Rect(x*CELL, y*CELL, CELL, CELL)
            pygame.draw.rect(screen, COLORS[piece.kind], rect.inflate(-2, -2), border_radius=6)

def draw_side(score, lines, next_kind, level, paused, game_over):
    panel_x = COLS * CELL + 10
    y = 20

    def text(t, f=font, color=TEXT_COLOR):
        nonlocal y
        img = f.render(t, True, color)
        screen.blit(img, (panel_x, y))
        y += img.get_height() + 8

    title = bigfont.render("TETRIS", True, TEXT_COLOR)
    screen.blit(title, (panel_x, y))
    y += 36
    text(f"Score: {score}")
    text(f"Lines: {lines}")
    text(f"Level: {level}")
    y += 4
    text("Next:")
    if next_kind:
        shape = SHAPES[next_kind]
        for r, row in enumerate(shape):
            for c, v in enumerate(row):
                if v:
                    rect = pygame.Rect(panel_x + 20 + c*CELL*0.7, y + r*CELL*0.7, CELL*0.7, CELL*0.7)
                    pygame.draw.rect(screen, COLORS[next_kind], rect.inflate(-2, -2), border_radius=6)
        y += 4*CELL
    y += 6
    # 全てASCIIで表記（文字化け対策）
    text("Left/Right  Move")
    text("Up          Rotate")
    text("Down        Drop (hold)")
    text("Space       Hard drop")
    text("P Pause   R Restart")

    if paused and not game_over:
        msg = bigfont.render("PAUSED", True, (120, 120, 200))
        screen.blit(msg, (panel_x, HEIGHT - 80))
    if game_over:
        msg = bigfont.render("GAME OVER", True, (200, 60, 60))
        screen.blit(msg, (panel_x, HEIGHT - 80))

def hard_drop(board, piece):
    dropped = 0
    while True:
        test = Piece(piece.kind)
        test.shape = [row[:] for row in piece.shape]
        test.x, test.y = piece.x, piece.y + 1
        if valid(board, test):
            piece.y += 1
            dropped += 1
        else:
            break
    return dropped

def calc_level(lines):
    return max(1, lines // 10 + 1)

def level_to_gravity(level):
    return max(GRAVITY_MIN, GRAVITY_START - (level - 1) * 3)

def main():
    board = empty_board()
    bag = create_bag()
    current = Piece(bag.pop())
    if not bag:
        bag = create_bag()
    next_kind = bag.pop()

    score = 0
    lines_total = 0
    tick = 0
    level = 1
    paused = False
    game_over = False

    while True:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p and not game_over:
                    paused = not paused
                if event.key == pygame.K_r:
                    return
                if paused or game_over:
                    continue
                if event.key == pygame.K_LEFT:
                    test = Piece(current.kind)
                    test.shape = [row[:] for row in current.shape]
                    test.x, test.y = current.x - 1, current.y
                    if valid(board, test):
                        current.x -= 1
                elif event.key == pygame.K_RIGHT:
                    test = Piece(current.kind)
                    test.shape = [row[:] for row in current.shape]
                    test.x, test.y = current.x + 1, current.y
                    if valid(board, test):
                        current.x += 1
                elif event.key == pygame.K_UP:
                    test = Piece(current.kind)
                    test.shape = rotate(current.shape)
                    test.x, test.y = current.x, current.y
                    for dx in [0, -1, 1]:
                        test.x = current.x + dx
                        if valid(board, test):
                            current.shape = [row[:] for row in test.shape]
                            current.x = test.x
                            break
                elif event.key == pygame.K_SPACE:
                    dropped = hard_drop(board, current)
                    score += dropped * 2

        # ↓長押しで高速落下：tick加算をブースト
        if not paused and not game_over:
            keys = pygame.key.get_pressed()
            tick += 3 if keys[pygame.K_DOWN] else 1

            if tick >= level_to_gravity(level):
                tick = 0
                test = Piece(current.kind)
                test.shape = [row[:] for row in current.shape]
                test.x, test.y = current.x, current.y + 1
                if valid(board, test):
                    current.y += 1
                else:
                    lock_piece(board, current)
                    board, cleared = clear_lines(board)
                    if cleared > 0:
                        score += [0, 100, 300, 500, 800][cleared]
                        lines_total += cleared
                        level = calc_level(lines_total)
                    current = Piece(next_kind)
                    if not bag:
                        bag = create_bag()
                    next_kind = bag.pop()
                    if not valid(board, current):
                        game_over = True

        draw_board(board)
        draw_piece(current)
        draw_side(score, lines_total, next_kind, level, paused, game_over)
        pygame.display.flip()

if __name__ == "__main__":
    while True:
        main()
