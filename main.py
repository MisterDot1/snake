import sys
import random
import pygame


WINDOW_WIDTH = 640
WINDOW_HEIGHT = 480
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE

SNAKE_SPEED_START = 10
SNAKE_SPEED_INCREMENT = 0.5

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 200, 0)
RED = (220, 50, 50)
GRAY = (40, 40, 40)
SILVER = (200, 200, 200)
WALL_COLOR = (120, 120, 120)


class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        self.direction = pygame.Vector2(1, 0)
        start_x = GRID_WIDTH // 2
        start_y = GRID_HEIGHT // 2
        self.body = [
            pygame.Vector2(start_x - 2, start_y),
            pygame.Vector2(start_x - 1, start_y),
            pygame.Vector2(start_x, start_y),
        ]
        self.grow_pending = 0

    def head(self):
        return self.body[-1]

    def set_direction(self, new_dir: pygame.Vector2):
        if len(self.body) < 2:
            self.direction = new_dir
            return
        # Prevent reversing directly into itself
        if (self.body[-1] - self.body[-2]) != -new_dir:
            self.direction = new_dir

    def move(self):
        new_head = self.head() + self.direction
        self.body.append(new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.body.pop(0)

    def grow(self, segments: int = 1):
        self.grow_pending += segments

    def collides_with_self(self) -> bool:
        head = self.head()
        return any(segment == head for segment in self.body[:-1])

    def collides_with_bounds(self) -> bool:
        head = self.head()
        return not (0 <= head.x < GRID_WIDTH and 0 <= head.y < GRID_HEIGHT)


class Food:
    def __init__(self, snake: Snake, blocked=None):
        self.position = pygame.Vector2(0, 0)
        self.respawn(snake, blocked)

    def respawn(self, snake: Snake, blocked=None):
        occupied = set((int(p.x), int(p.y)) for p in snake.body)
        if blocked:
            occupied |= set(blocked)
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(0, GRID_HEIGHT - 1)
            if (x, y) not in occupied:
                self.position = pygame.Vector2(x, y)
                return


class Saw:
    def __init__(self, start: pygame.Vector2, direction: pygame.Vector2, axis: str = "x"):
        self.grid_position = start
        self.direction = direction
        self.axis = axis  # 'x' or 'y'
        self.angle_degrees = 0.0
        self.move_every_ticks = 1
        self._tick_counter = 0
        self._initial = (start.copy(), direction.copy(), axis)

    def update(self):
        self._tick_counter += 1
        self.angle_degrees = (self.angle_degrees + 12) % 360
        if self._tick_counter % self.move_every_ticks == 0:
            next_pos = self.grid_position + self.direction
            if self.axis == "x":
                if not (0 <= next_pos.x < GRID_WIDTH):
                    self.direction.x *= -1
                    next_pos = self.grid_position + self.direction
            else:
                if not (0 <= next_pos.y < GRID_HEIGHT):
                    self.direction.y *= -1
                    next_pos = self.grid_position + self.direction
            self.grid_position = next_pos

    def reset(self):
        start, direction, axis = self._initial
        self.grid_position = start.copy()
        self.direction = direction.copy()
        self.axis = axis
        self.angle_degrees = 0.0
        self.move_every_ticks = 1
        self._tick_counter = 0

    def cell(self) -> pygame.Vector2:
        return self.grid_position

    def cell_tuple(self):
        return (int(self.grid_position.x), int(self.grid_position.y))


def create_saws():
    return [
        Saw(pygame.Vector2(3, GRID_HEIGHT // 4), pygame.Vector2(1, 0), "x"),
        Saw(pygame.Vector2(GRID_WIDTH - 4, (GRID_HEIGHT * 3) // 4), pygame.Vector2(-1, 0), "x"),
        Saw(pygame.Vector2(GRID_WIDTH // 2, 2), pygame.Vector2(0, 1), "y"),
    ]


def draw_grid(surface):
    surface.fill(BLACK)
    for x in range(0, WINDOW_WIDTH, GRID_SIZE):
        pygame.draw.line(surface, GRAY, (x, 0), (x, WINDOW_HEIGHT))
    for y in range(0, WINDOW_HEIGHT, GRID_SIZE):
        pygame.draw.line(surface, GRAY, (0, y), (WINDOW_WIDTH, y))


def draw_rect_cell(surface, color, position: pygame.Vector2):
    rect = pygame.Rect(
        int(position.x) * GRID_SIZE,
        int(position.y) * GRID_SIZE,
        GRID_SIZE,
        GRID_SIZE,
    )
    pygame.draw.rect(surface, color, rect)


def draw_walls(surface, wall_cells):
    for (x, y) in wall_cells:
        draw_rect_cell(surface, WALL_COLOR, pygame.Vector2(x, y))


def generate_walls():
    cells = set()
    margin = 3
    vx1 = GRID_WIDTH // 3
    vx2 = (GRID_WIDTH * 2) // 3
    hy1 = GRID_HEIGHT // 3
    hy2 = (GRID_HEIGHT * 2) // 3
    for y in range(margin, GRID_HEIGHT - margin):
        cells.add((vx1, y))
        cells.add((vx2, y))
    for x in range(margin, WINDOW_WIDTH // GRID_SIZE - margin):
        cells.add((x, hy1))
        cells.add((x, hy2))
    # Gate openings to avoid fully blocking paths
    for dy in range(-1, 2):
        cells.discard((vx1, hy1 + dy))
        cells.discard((vx2, hy2 + dy))
    return cells


def draw_saw(surface, cell: pygame.Vector2, angle_degrees: float):
    center_x = int(cell.x) * GRID_SIZE + GRID_SIZE // 2
    center_y = int(cell.y) * GRID_SIZE + GRID_SIZE // 2
    radius = GRID_SIZE // 2 - 2

    pygame.draw.circle(surface, SILVER, (center_x, center_y), radius)

    num_teeth = 8
    for i in range(num_teeth):
        local_angle = (angle_degrees + i * (360 / num_teeth)) * (3.14159265 / 180.0)
        vec = pygame.math.Vector2(1, 0).rotate_rad(local_angle)
        tip_x = center_x + int((radius + 2) * vec.x)
        tip_y = center_y + int((radius + 2) * vec.y)
        base_x = center_x + int((radius - 4) * vec.x)
        base_y = center_y + int((radius - 4) * vec.y)
        pygame.draw.line(surface, BLACK, (base_x, base_y), (tip_x, tip_y), 2)


def main():
    pygame.init()
    pygame.display.set_caption("Snake")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 20)

    snake = Snake()
    saws = create_saws()
    walls = generate_walls()
    blocked_init = set(s.cell_tuple() for s in saws) | set(walls)
    food = Food(snake, blocked=blocked_init)

    score = 0
    speed = SNAKE_SPEED_START
    running = True
    paused = False

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE,):
                    running = False
                elif event.key == pygame.K_p:
                    paused = not paused
                elif event.key in (pygame.K_UP, pygame.K_w):
                    snake.set_direction(pygame.Vector2(0, -1))
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    snake.set_direction(pygame.Vector2(0, 1))
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    snake.set_direction(pygame.Vector2(-1, 0))
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    snake.set_direction(pygame.Vector2(1, 0))

        if paused:
            clock.tick(10)
            continue

        snake.move()
        for saw in saws:
            saw.update()

        # Check collisions
        if (
            snake.collides_with_bounds()
            or snake.collides_with_self()
            or any(snake.head() == saw.cell() for saw in saws)
            or (int(snake.head().x), int(snake.head().y)) in walls
        ):
            # Game over: reset state
            score = 0
            speed = SNAKE_SPEED_START
            snake.reset()
            saws = create_saws()
            walls = generate_walls()
            blocked_now = set(s.cell_tuple() for s in saws) | set(walls)
            food.respawn(snake, blocked=blocked_now)

        if snake.head() == food.position:
            score += 1
            speed = min(25, speed + SNAKE_SPEED_INCREMENT)
            snake.grow(1)
            blocked_now = set(s.cell_tuple() for s in saws) | set(walls)
            food.respawn(snake, blocked=blocked_now)

        # Draw
        draw_grid(screen)
        for segment in snake.body:
            draw_rect_cell(screen, GREEN, segment)
        draw_rect_cell(screen, RED, food.position)
        draw_walls(screen, walls)
        for saw in saws:
            draw_saw(screen, saw.cell(), saw.angle_degrees)

        score_text = font.render(f"Score: {score}", True, WHITE)
        info_text = font.render("Arrows/WASD to move, P pause, Esc quit", True, WHITE)
        screen.blit(score_text, (10, 8))
        screen.blit(info_text, (10, WINDOW_HEIGHT - 28))

        pygame.display.flip()
        clock.tick(speed)

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()


