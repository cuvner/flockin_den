import pygame
import math
import random

WIDTH, HEIGHT = 900, 650
NUM_BOIDS = 60
BOID_SPEED = 3.0
DEN_MAX_SPEED = 6.0

WHITE   = (245, 245, 245)
BLACK   = (20,  20,  20)
BLUE    = (60,  120, 220)
GOLD    = (255, 200,  30)
RED     = (200,  40,  40)

PERCEPTION_RADIUS  = 80
SEPARATION_RADIUS  = 28
SEPARATION_WEIGHT  = 0.12
ALIGNMENT_WEIGHT   = 0.06
COHESION_WEIGHT    = 0.004
ATTRACTION_WEIGHT  = 0.006


def limit(vx, vy, max_speed):
    speed = math.hypot(vx, vy)
    if speed > max_speed and speed > 0:
        scale = max_speed / speed
        return vx * scale, vy * scale
    return vx, vy


class Den:
    def __init__(self):
        self.x = WIDTH / 2
        self.y = HEIGHT / 2
        self.vx = 0.0
        self.vy = 0.0
        self._font = None

    def update(self):
        mx, my = pygame.mouse.get_pos()
        dx, dy = mx - self.x, my - self.y
        dist = math.hypot(dx, dy)
        if dist > 4:
            self.vx += (dx / dist) * 1.2
            self.vy += (dy / dist) * 1.2
        self.vx *= 0.82
        self.vy *= 0.82
        self.vx, self.vy = limit(self.vx, self.vy, DEN_MAX_SPEED)
        self.x = max(0, min(WIDTH,  self.x + self.vx))
        self.y = max(0, min(HEIGHT, self.y + self.vy))

    def draw(self, surface):
        if self._font is None:
            self._font = pygame.font.SysFont("Arial", 16, bold=True)
        ix, iy = int(self.x), int(self.y)
        pygame.draw.circle(surface, GOLD, (ix, iy), 14)
        pygame.draw.circle(surface, RED,  (ix, iy), 14, 3)
        label = self._font.render("den", True, BLACK)
        surface.blit(label, (ix - label.get_width() // 2, iy - 30))


class Boid:
    def __init__(self):
        self.x  = random.uniform(0, WIDTH)
        self.y  = random.uniform(0, HEIGHT)
        angle   = random.uniform(0, 2 * math.pi)
        self.vx = math.cos(angle) * BOID_SPEED
        self.vy = math.sin(angle) * BOID_SPEED

    def update(self, boids, den):
        # accumulate flocking forces
        avg_vx = avg_vy = 0.0   # alignment
        avg_cx = avg_cy = 0.0   # cohesion centre
        sep_x  = sep_y  = 0.0   # separation push
        n_seen = n_close = 0

        for other in boids:
            if other is self:
                continue
            dx = other.x - self.x
            dy = other.y - self.y
            dist = math.hypot(dx, dy)
            if dist < PERCEPTION_RADIUS:
                avg_vx += other.vx;  avg_vy += other.vy
                avg_cx += other.x;   avg_cy += other.y
                n_seen += 1
                if 0 < dist < SEPARATION_RADIUS:
                    sep_x -= dx / dist
                    sep_y -= dy / dist
                    n_close += 1

        ax = ay = 0.0

        if n_seen:
            ax += (avg_vx / n_seen - self.vx) * ALIGNMENT_WEIGHT
            ay += (avg_vy / n_seen - self.vy) * ALIGNMENT_WEIGHT
            ax += (avg_cx / n_seen - self.x)  * COHESION_WEIGHT
            ay += (avg_cy / n_seen - self.y)  * COHESION_WEIGHT

        if n_close:
            ax += sep_x * SEPARATION_WEIGHT
            ay += sep_y * SEPARATION_WEIGHT

        # attraction to den
        ddx, ddy = den.x - self.x, den.y - self.y
        ddist = math.hypot(ddx, ddy)
        if ddist > 0:
            ax += (ddx / ddist) * ATTRACTION_WEIGHT * min(ddist, 200)
            ay += (ddy / ddist) * ATTRACTION_WEIGHT * min(ddist, 200)

        self.vx, self.vy = limit(self.vx + ax, self.vy + ay, BOID_SPEED)
        self.x = (self.x + self.vx) % WIDTH
        self.y = (self.y + self.vy) % HEIGHT

    def draw(self, surface):
        angle = math.atan2(self.vy, self.vx)
        tip   = (self.x + math.cos(angle)         * 10,
                 self.y + math.sin(angle)         * 10)
        left  = (self.x + math.cos(angle + 2.35)  * 6,
                 self.y + math.sin(angle + 2.35)  * 6)
        right = (self.x + math.cos(angle - 2.35)  * 6,
                 self.y + math.sin(angle - 2.35)  * 6)
        pygame.draw.polygon(surface, BLUE, [tip, left, right])


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Flock Den  —  move your mouse to lead the flock")
    clock  = pygame.time.Clock()
    font   = pygame.font.SysFont("Arial", 14)

    den   = Den()
    boids = [Boid() for _ in range(NUM_BOIDS)]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        den.update()
        for b in boids:
            b.update(boids, den)

        screen.fill(WHITE)
        for b in boids:
            b.draw(screen)
        den.draw(screen)

        hint = font.render("Move mouse to guide den  |  ESC to quit", True, (160, 160, 160))
        screen.blit(hint, (10, HEIGHT - 22))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
