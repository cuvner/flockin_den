import pygame
import math
import random
import sys

WIDTH, HEIGHT = 0, 0  # resolved at runtime from the display
DEN_MAX_SPEED = 4.5

# neon palette
BG           = (5,   5,  15)       # near-black background
NEON_CYAN    = (0,   255, 220)     # attentive boids
NEON_PINK    = (255,  0,  180)     # distracted boids
NEON_YELLOW  = (255, 240,   0)     # den fill
NEON_ORANGE  = (255, 100,   0)     # den ring
NEON_GREEN   = (0,   255, 100)     # HUD text
TRAIL_ALPHA  = 18                  # lower = longer trails (0-255)

PERCEPTION_RADIUS = 80
SEPARATION_RADIUS = 28
SEPARATION_WEIGHT = 0.12
ALIGNMENT_WEIGHT  = 0.06
COHESION_WEIGHT   = 0.004
ATTRACTION_WEIGHT = 0.006
BOID_SPEED        = 3.0

RESET_SECONDS  = 30 * 60
SPAWN_INTERVAL = 8
START_BOIDS    = 20
MAX_BOIDS      = 1000
WANDER_CHANGE  = 0.04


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
        self._wander_angle += random.uniform(-WANDER_CHANGE, WANDER_CHANGE)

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

        R = 14
        if self.x <= R:
            self.x  = R;            self.vx = abs(self.vx)
            self._wander_angle = math.pi - self._wander_angle
        elif self.x >= WIDTH - R:
            self.x  = WIDTH - R;    self.vx = -abs(self.vx)
            self._wander_angle = math.pi - self._wander_angle
        if self.y <= R:
            self.y  = R;            self.vy = abs(self.vy)
            self._wander_angle = -self._wander_angle
        elif self.y >= HEIGHT - R:
            self.y  = HEIGHT - R;   self.vy = -abs(self.vy)
            self._wander_angle = -self._wander_angle

    def draw(self, surface):
        if self._font is None:
            self._font = pygame.font.SysFont("Arial", 16, bold=True)
        ix, iy = int(self.x), int(self.y)
        # outer glow rings
        pygame.draw.circle(surface, (80, 40, 0),    (ix, iy), 22)
        pygame.draw.circle(surface, NEON_ORANGE,    (ix, iy), 18, 2)
        pygame.draw.circle(surface, NEON_YELLOW,    (ix, iy), 14)
        pygame.draw.circle(surface, NEON_ORANGE,    (ix, iy), 14, 2)
        label = self._font.render("den", True, NEON_YELLOW)
        surface.blit(label, (ix - label.get_width() // 2, iy - 32))


class Boid:
    def __init__(self):
        self.x  = random.uniform(0, WIDTH)
        self.y  = random.uniform(0, HEIGHT)
        angle   = random.uniform(0, 2 * math.pi)

        self.speed  = BOID_SPEED * random.uniform(0.75, 1.35)
        self.sep_w  = SEPARATION_WEIGHT * random.uniform(0.6, 1.6)
        self.ali_w  = ALIGNMENT_WEIGHT  * random.uniform(0.4, 1.8)
        self.coh_w  = COHESION_WEIGHT   * random.uniform(0.4, 1.8)

        self.attention       = random.uniform(0.2, 1.0)
        self._att_drift      = random.uniform(-0.003, 0.003)
        self._distract_timer = 0

        self.vx = math.cos(angle) * self.speed
        self.vy = math.sin(angle) * self.speed

    def update(self, boids, den):
        self.attention += self._att_drift + random.uniform(-0.001, 0.001)
        self.attention  = max(0.0, min(1.0, self.attention))
        if random.random() < 0.003:
            self._att_drift = random.uniform(-0.004, 0.004)

        if self._distract_timer > 0:
            self._distract_timer -= 1
        elif random.random() < 0.002:
            self._distract_timer = random.randint(60, 200)
            self.attention = random.uniform(0.0, 0.2)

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
            ax += (avg_vx / n_seen - self.vx) * self.ali_w
            ay += (avg_vy / n_seen - self.vy) * self.ali_w
            ax += (avg_cx / n_seen - self.x)  * self.coh_w
            ay += (avg_cy / n_seen - self.y)  * self.coh_w
        if n_close:
            ax += sep_x * self.sep_w
            ay += sep_y * self.sep_w

        if self.attention > 0.05:
            ddx, ddy = den.x - self.x, den.y - self.y
            ddist = math.hypot(ddx, ddy)
            if ddist > 0:
                pull = ATTRACTION_WEIGHT * min(ddist, 200) * self.attention
                ax += (ddx / ddist) * pull
                ay += (ddy / ddist) * pull

        if random.random() < 0.007:
            a = random.uniform(0, 2 * math.pi)
            ax += math.cos(a) * random.uniform(0.5, 2.0)
            ay += math.sin(a) * random.uniform(0.5, 2.0)

        self.vx, self.vy = limit(self.vx + ax, self.vy + ay, self.speed)
        self.x = (self.x + self.vx) % WIDTH
        self.y = (self.y + self.vy) % HEIGHT

    def draw(self, surface):
        # interpolate neon cyan (attentive) → neon pink (distracted)
        t = 1.0 - self.attention
        colour = (
            int(NEON_CYAN[0] + t * (NEON_PINK[0] - NEON_CYAN[0])),
            int(NEON_CYAN[1] + t * (NEON_PINK[1] - NEON_CYAN[1])),
            int(NEON_CYAN[2] + t * (NEON_PINK[2] - NEON_CYAN[2])),
        )
        angle = math.atan2(self.vy, self.vx)
        tip   = (self.x + math.cos(angle)        * 10,
                 self.y + math.sin(angle)        * 10)
        left  = (self.x + math.cos(angle + 2.35) * 6,
                 self.y + math.sin(angle + 2.35) * 6)
        right = (self.x + math.cos(angle - 2.35) * 6,
                 self.y + math.sin(angle - 2.35) * 6)
        pygame.draw.polygon(surface, colour, [tip, left, right])


def make_sim():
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

    # semi-transparent dark overlay drawn each frame to create trails
    fade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    fade.fill((*BG, TRAIL_ALPHA))

    # fill background once before the loop so there's no white flash
    screen.fill(BG)

    den, boids, session_start = make_sim()
    last_spawn = session_start

    while True:
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                pygame.quit()
                sys.exit()

        elapsed_ms = now - session_start

        if elapsed_ms >= RESET_SECONDS * 1000:
            screen.fill(BG)          # clear trails on reset
            den, boids, session_start = make_sim()
            last_spawn = session_start
            now        = session_start
            elapsed_ms = 0

        if len(boids) < MAX_BOIDS and (now - last_spawn) >= SPAWN_INTERVAL * 1000:
            boids.append(Boid())
            last_spawn = now

        den.update()
        for b in boids:
            b.update(boids, den)

        # fade previous frame instead of clearing — this makes the trails
        screen.blit(fade, (0, 0))

        for b in boids:
            b.draw(screen)
        den.draw(screen)

        elapsed_s   = elapsed_ms / 1000
        remaining_s = RESET_SECONDS - elapsed_s
        info = (f"boids: {len(boids)}  |  "
                f"elapsed: {fmt_time(elapsed_s)}  |  "
                f"reset in: {fmt_time(remaining_s)}  |  "
                f"ESC to quit")
        screen.blit(font.render(info, True, NEON_GREEN), (10, HEIGHT - 22))

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
