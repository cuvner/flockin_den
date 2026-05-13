import pygame
import math
import random

WIDTH, HEIGHT = 0, 0  # resolved at runtime from the display
DEN_MAX_SPEED = 4.5

WHITE = (245, 245, 245)
BLACK = (20,  20,  20)
BLUE  = (60,  120, 220)
GOLD  = (255, 200,  30)
RED   = (200,  40,  40)
GREY  = (160, 160, 160)

PERCEPTION_RADIUS = 80
SEPARATION_RADIUS = 28
SEPARATION_WEIGHT = 0.12
ALIGNMENT_WEIGHT  = 0.06
COHESION_WEIGHT   = 0.004
ATTRACTION_WEIGHT = 0.006
BOID_SPEED        = 3.0

RESET_SECONDS     = 30 * 60        # 30 minutes
SPAWN_INTERVAL    = 8              # seconds between new boids
START_BOIDS       = 20
MAX_BOIDS         = 1000
WANDER_CHANGE     = 0.04           # how quickly den wanders


def limit(vx, vy, max_speed):
    speed = math.hypot(vx, vy)
    if speed > max_speed > 0:
        f = max_speed / speed
        return vx * f, vy * f
    return vx, vy


class Den:
    def __init__(self):
        self.x  = random.uniform(100, WIDTH  - 100)
        self.y  = random.uniform(100, HEIGHT - 100)
        angle   = random.uniform(0, 2 * math.pi)
        self.vx = math.cos(angle) * DEN_MAX_SPEED * 0.5
        self.vy = math.sin(angle) * DEN_MAX_SPEED * 0.5
        self._wander_angle = angle
        self._font = None

    def update(self):
        # drift wander angle slowly
        self._wander_angle += random.uniform(-WANDER_CHANGE, WANDER_CHANGE)

        # steer toward a point on a circle ahead
        look_ahead = 60
        wx = self.x + math.cos(self._wander_angle) * look_ahead
        wy = self.y + math.sin(self._wander_angle) * look_ahead
        dx, dy = wx - self.x, wy - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.vx += (dx / dist) * 0.4
            self.vy += (dy / dist) * 0.4

        self.vx *= 0.96
        self.vy *= 0.96
        self.vx, self.vy = limit(self.vx, self.vy, DEN_MAX_SPEED)
        self.x += self.vx
        self.y += self.vy

        # hard bounce off walls — reflect velocity and wander angle
        R = 14  # den circle radius
        if self.x <= R:
            self.x  = R
            self.vx = abs(self.vx)
            self._wander_angle = math.pi - self._wander_angle
        elif self.x >= WIDTH - R:
            self.x  = WIDTH - R
            self.vx = -abs(self.vx)
            self._wander_angle = math.pi - self._wander_angle
        if self.y <= R:
            self.y  = R
            self.vy = abs(self.vy)
            self._wander_angle = -self._wander_angle
        elif self.y >= HEIGHT - R:
            self.y  = HEIGHT - R
            self.vy = -abs(self.vy)
            self._wander_angle = -self._wander_angle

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
        avg_vx = avg_vy = 0.0
        avg_cx = avg_cy = 0.0
        sep_x  = sep_y  = 0.0
        n_seen = n_close = 0

        for other in boids:
            if other is self:
                continue
            dx   = other.x - self.x
            dy   = other.y - self.y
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
        tip   = (self.x + math.cos(angle)        * 10,
                 self.y + math.sin(angle)        * 10)
        left  = (self.x + math.cos(angle + 2.35) * 6,
                 self.y + math.sin(angle + 2.35) * 6)
        right = (self.x + math.cos(angle - 2.35) * 6,
                 self.y + math.sin(angle - 2.35) * 6)
        pygame.draw.polygon(surface, BLUE, [tip, left, right])


def make_sim():
    """Return a fresh (den, boids, timers) tuple."""
    return Den(), [Boid() for _ in range(START_BOIDS)], pygame.time.get_ticks()


def fmt_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def main():
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    global WIDTH, HEIGHT
    WIDTH, HEIGHT = screen.get_size()
    pygame.display.set_caption("Flock Den")
    clock = pygame.time.Clock()
    font  = pygame.font.SysFont("Arial", 14)

    den, boids, session_start = make_sim()
    last_spawn = session_start

    running = True
    while running:
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        elapsed_ms = now - session_start

        # reset after 30 minutes
        if elapsed_ms >= RESET_SECONDS * 1000:
            den, boids, session_start = make_sim()
            last_spawn = session_start
            now = session_start
            elapsed_ms = 0

        # spawn a new boid every SPAWN_INTERVAL seconds
        if len(boids) < MAX_BOIDS and (now - last_spawn) >= SPAWN_INTERVAL * 1000:
            boids.append(Boid())
            last_spawn = now

        den.update()
        for b in boids:
            b.update(boids, den)

        screen.fill(WHITE)
        for b in boids:
            b.draw(screen)
        den.draw(screen)

        elapsed_s   = elapsed_ms / 1000
        remaining_s = RESET_SECONDS - elapsed_s
        info = (f"boids: {len(boids)}  |  "
                f"elapsed: {fmt_time(elapsed_s)}  |  "
                f"reset in: {fmt_time(remaining_s)}  |  "
                f"ESC to quit")
        screen.blit(font.render(info, True, GREY), (10, HEIGHT - 22))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
