import pygame
import sys
import random
import time

pygame.init()

# Khởi tạo mixer và âm thanh
pygame.mixer.init()

# Nhạc nền (MP3)
pygame.mixer.music.load("background.mp3")
pygame.mixer.music.play(-1)  # -1 để loop vô hạn

# Hiệu ứng (MP3)
explosion_sound = pygame.mixer.Sound("explosion.mp3")
clap_sound = pygame.mixer.Sound("clap.mp3")

# Tùy chỉnh âm lượng
pygame.mixer.music.set_volume(0.5)
explosion_sound.set_volume(0.8)
clap_sound.set_volume(0.7)

CELL_SIZE = 25
TOP_BAR_HEIGHT = 60

GRAY = (192, 192, 192)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)

font = pygame.font.SysFont("consolas", 24, bold=True)

NUM_COLORS = {
    1: (0, 0, 255),
    2: (0, 128, 0),
    3: (255, 0, 0),
    4: (0, 0, 128),
    5: (128, 0, 0),
    6: (0, 128, 128),
    7: (0, 0, 0),
    8: (128, 128, 128)
}

MODES = {
    "Beginner": {"width": 9, "height": 9, "mines": 10},
    "Intermediate": {"width": 16, "height": 16, "mines": 40},
    "Expert": {"width": 30, "height": 16, "mines": 99},
}

# Load ảnh mặt cười
smile_img = pygame.image.load("smile.png")
dead_img = pygame.image.load("dead.png")
cool_img = pygame.image.load("cool.png")

# Resize cho vừa ô mặt cười
smile_img = pygame.transform.scale(smile_img, (50, 40))
dead_img = pygame.transform.scale(dead_img, (50, 40))
cool_img = pygame.transform.scale(cool_img, (50, 40))

def choose_mode(screen):
    screen.fill(GRAY)
    title = font.render("Chọn chế độ chơi", True, BLACK)
    screen.blit(title, (200, 50))

    buttons = []
    modes = list(MODES.keys())
    for i, mode in enumerate(modes):
        rect = pygame.Rect(200, 120 + i*70, 200, 50)
        pygame.draw.rect(screen, WHITE, rect)
        text = font.render(mode, True, BLACK)
        screen.blit(text, (rect.x + 20, rect.y + 10))
        buttons.append((rect, mode))

    pygame.display.flip()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                for rect, mode in buttons:
                    if rect.collidepoint(mx, my):
                        return MODES[mode]

def init_grid(GRID_WIDTH, GRID_HEIGHT, NUM_MINES):
    grid = [[0 for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    mines = set()
    while len(mines) < NUM_MINES:
        x = random.randint(0, GRID_WIDTH-1)
        y = random.randint(0, GRID_HEIGHT-1)
        mines.add((x, y))
    for (mx, my) in mines:
        grid[my][mx] = -1
        for dy in [-1,0,1]:
            for dx in [-1,0,1]:
                nx, ny = mx+dx, my+dy
                if 0 <= nx < GRID_WIDTH and 0 <= ny < GRID_HEIGHT and grid[ny][nx] != -1:
                    grid[ny][nx] += 1
    return grid, mines

def draw_top_bar(screen, mine_count, timer, WIDTH, face_img):
    pygame.draw.rect(screen, GRAY, (0, 0, WIDTH, TOP_BAR_HEIGHT))
    mine_text = font.render(f"{mine_count:03}", True, RED, BLACK)
    screen.blit(mine_text, (10, 15))
    smiley_rect = pygame.Rect(WIDTH//2 - 25, 10, 50, 40)
    pygame.draw.rect(screen, YELLOW, smiley_rect)
    screen.blit(face_img, (WIDTH//2 - 25, 10))  # vẽ ảnh mặt cười
    timer_text = font.render(f"{timer:03}", True, RED, BLACK)
    screen.blit(timer_text, (WIDTH - 100, 15))
    return smiley_rect

def draw_grid(screen, grid, revealed, flags, GRID_WIDTH, GRID_HEIGHT, mines, exploded_mine, game_over):
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            rect = pygame.Rect(x*CELL_SIZE, y*CELL_SIZE + TOP_BAR_HEIGHT, CELL_SIZE, CELL_SIZE)
            if revealed[y][x]:
                pygame.draw.rect(screen, WHITE, rect)
                if grid[y][x] > 0:
                    num_text = font.render(str(grid[y][x]), True, NUM_COLORS[grid[y][x]])
                    screen.blit(num_text, (x*CELL_SIZE+6, y*CELL_SIZE+TOP_BAR_HEIGHT+2))
                elif grid[y][x] == -1:
                    color = RED if exploded_mine == (x, y) else BLACK
                    pygame.draw.circle(screen, color, rect.center, CELL_SIZE//3)
            else:
                pygame.draw.rect(screen, GRAY, rect)
                if flags[y][x]:
                    pygame.draw.polygon(screen, RED, [(rect.left+5, rect.top+5),
                                                      (rect.left+5, rect.top+20),
                                                      (rect.left+20, rect.top+12)])
                    if game_over and (x, y) not in mines:
                        pygame.draw.line(screen, BLACK, rect.topleft, rect.bottomright, 2)
                        pygame.draw.line(screen, BLACK, rect.topright, rect.bottomleft, 2)
            pygame.draw.rect(screen, BLACK, rect, 1)

def flood_fill(x, y, grid, revealed, flags, GRID_WIDTH, GRID_HEIGHT):
    if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
        return
    if revealed[y][x] or flags[y][x]:
        return
    revealed[y][x] = True
    if grid[y][x] == 0:
        for dy in [-1,0,1]:
            for dx in [-1,0,1]:
                if dx != 0 or dy != 0:
                    flood_fill(x+dx, y+dy, grid, revealed, flags, GRID_WIDTH, GRID_HEIGHT)

def check_win(grid, revealed, GRID_WIDTH, GRID_HEIGHT):
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            if not revealed[y][x] and grid[y][x] != -1:
                return False
    return True

def reveal_all_mines(mines, revealed):
    for (mx, my) in mines:
        revealed[my][mx] = True

def run_game(mode):
    GRID_WIDTH = mode["width"]
    GRID_HEIGHT = mode["height"]
    NUM_MINES = mode["mines"]

    WIDTH = GRID_WIDTH * CELL_SIZE
    HEIGHT = GRID_HEIGHT * CELL_SIZE + TOP_BAR_HEIGHT
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Minesweeper")

    grid, mines = init_grid(GRID_WIDTH, GRID_HEIGHT, NUM_MINES)
    revealed = [[False]*GRID_WIDTH for _ in range(GRID_HEIGHT)]
    flags = [[False]*GRID_WIDTH for _ in range(GRID_HEIGHT)]
    game_over = False
    win = False
    start_time = time.time()
    exploded_mine = None
    clock = pygame.time.Clock()

    while True:
        timer = int(time.time() - start_time) if not game_over else timer
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos
                smiley_rect = pygame.Rect(WIDTH//2 - 25, 10, 50, 40)
                if my < TOP_BAR_HEIGHT and smiley_rect.collidepoint(mx, my):
                    if game_over:
                        return
                    else:
                        grid, mines = init_grid(GRID_WIDTH, GRID_HEIGHT, NUM_MINES)
                        revealed = [[False]*GRID_WIDTH for _ in range(GRID_HEIGHT)]
                        flags = [[False]*GRID_WIDTH for _ in range(GRID_HEIGHT)]
                        game_over = False
                        win = False
                        exploded_mine = None
                        start_time = time.time()
                elif not game_over:
                    gx = mx // CELL_SIZE
                    gy = (my - TOP_BAR_HEIGHT) // CELL_SIZE
                    if 0 <= gx < GRID_WIDTH and 0 <= gy < GRID_HEIGHT:
                        if event.button == 1:  # click chuột trái
                            if not flags[gy][gx]:
                                if grid[gy][gx] == -1:
                                    game_over = True
                                    exploded_mine = (gx, gy)
                                    reveal_all_mines(mines, revealed)
                                    explosion_sound.play()
                                elif grid[gy][gx] == 0:
                                    flood_fill(gx, gy, grid, revealed, flags, GRID_WIDTH, GRID_HEIGHT)
                                else:
                                    revealed[gy][gx] = True
                        elif event.button == 3:  # click chuột phải
                            flags[gy][gx] = not flags[gy][gx]

        if not game_over and check_win(grid, revealed, GRID_WIDTH, GRID_HEIGHT):
            win = True
            game_over = True
            reveal_all_mines(mines, revealed)
            clap_sound.play()

        # Vẽ giao diện
        screen.fill(GRAY)
        face_img = smile_img
        if game_over:
            face_img = dead_img if not win else cool_img

        smiley_rect = draw_top_bar(
            screen,
            NUM_MINES - sum(sum(1 for f in row if f) for row in flags),
            timer,
            WIDTH,
            face_img
        )
        draw_grid(screen, grid, revealed, flags, GRID_WIDTH, GRID_HEIGHT, mines, exploded_mine, game_over)

        pygame.display.flip()
        clock.tick(30)

def main():
    while True:
        menu_screen = pygame.display.set_mode((600, 400))
        mode = choose_mode(menu_screen)
        run_game(mode)

if __name__ == "__main__":
    main()

