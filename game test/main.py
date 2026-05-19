import pygame
import random
import sys
import math

pygame.init()

W, H = 800, 600
WORLD_W = 4000
FPS = 60
GRAVITY = 0.5
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Bullet Requiem · 简易版")
clock = pygame.time.Clock()
font = pygame.font.SysFont("simhei", 24)
font_big = pygame.font.SysFont("simhei", 48)

# --- 地图 ---
ground_segments = [
    (0, H - 40, 600, 40), (700, H - 40, 500, 40),
    (1300, H - 40, 800, 40), (2200, H - 40, 400, 40),
    (2700, H - 40, 600, 40), (3400, H - 40, 600, 40),
]
platforms = [
    (300, H - 160, 120, 16), (800, H - 260, 100, 16),
    (1100, H - 160, 120, 16), (1600, H - 220, 100, 16),
    (1800, H - 320, 100, 16), (2500, H - 180, 120, 16),
    (2900, H - 260, 100, 16), (3200, H - 160, 120, 16),
]

def get_rects():
    rects = []
    for g in ground_segments: rects.append(pygame.Rect(*g))
    for p in platforms: rects.append(pygame.Rect(*p))
    return rects

FLAG_X = 3900

# --- 静态背景（哥特教堂风格） ---
bg = pygame.Surface((W, H))
for y in range(H):
    t = y / H
    r = int(15 + t * 25)
    g = int(10 + t * 15)
    b = int(25 + t * 30)
    pygame.draw.line(bg, (r, g, b), (0, y), (W, y))

def draw_gothic_arch(surf, x, y, w, h):
    pygame.draw.rect(surf, (40, 35, 50), (x, y + h // 2, w, h // 2))
    pygame.draw.ellipse(surf, (40, 35, 50), (x, y, w, h))
    inner_w = w - 12; inner_h = h - 12
    pygame.draw.rect(surf, (60, 50, 70), (x + 6, y + h // 2 + 6, inner_w, inner_h // 2 - 6))
    pygame.draw.ellipse(surf, (60, 50, 70), (x + 6, y + 6, inner_w, inner_h))
    for c in range(3):
        cx = x + 6 + inner_w // 6 + c * (inner_w // 3)
        cy = y + h // 2 + 8
        pygame.draw.circle(surf, (180, 120, 60, 100), (cx, cy), 6)
        pygame.draw.circle(surf, (100, 60, 30), (cx, cy), 2)
    for r in range(3):
        rx = x + 6 + inner_w // 6 + r * (inner_w // 3)
        ry = y + h // 2 + 26
        pygame.draw.circle(surf, (120, 60, 120, 80), (rx, ry), 4)
        pygame.draw.circle(surf, (60, 20, 60), (rx, ry), 2)

draw_gothic_arch(bg, 80, 30, 120, 200)
draw_gothic_arch(bg, 350, 20, 160, 240)
draw_gothic_arch(bg, 620, 40, 100, 180)
for i in range(0, W, 40):
    pygame.draw.rect(bg, (30, 28, 38), (i, H - 40, 40, 40))
    if (i // 40) % 2:
        pygame.draw.rect(bg, (35, 32, 42), (i + 2, H - 38, 36, 36))
for _ in range(3):
    x = random.randint(20, W - 20)
    h = 30 + random.randint(0, 30)
    pygame.draw.polygon(bg, (25, 25, 35), [(x - 8, H - 40), (x, H - 40 - h), (x + 8, H - 40)])
for _ in range(2):
    x = random.randint(30, W - 30)
    pygame.draw.ellipse(bg, (60, 30, 30, 60), (x - 8, H - 44, 16, 10))

# --- 相机 ---
class Camera:
    def __init__(self): self.x = 0
    def update(self, target):
        self.x = target.x - W // 2 + target.w // 2
        self.x = max(0, min(self.x, WORLD_W - W))
    def apply(self, r):
        if isinstance(r, pygame.Rect): return r.move(-self.x, 0)
        return (r[0] - self.x, r[1], r[2], r[3])

# --- 子弹/抛射物 ---
class Projectile:
    def __init__(self, x, y, dx, dy):
        self.x = x; self.y = y; self.dx = dx; self.dy = dy
        speed = 12
        length = math.hypot(dx, dy)
        if length > 0:
            self.dx = dx / length * speed; self.dy = dy / length * speed
        self.max_dist = 350; self.start_x = x; self.start_y = y
        self.radius = 5; self.alive = True; self.trail = []

    def update(self, solids):
        self.trail.append((self.x, self.y))
        if len(self.trail) > 6: self.trail.pop(0)
        self.x += self.dx; self.y += self.dy
        if math.hypot(self.x - self.start_x, self.y - self.start_y) > self.max_dist:
            self.alive = False
        r = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)
        for s in solids:
            if r.colliderect(s): self.alive = False; break

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, cam):
        sx, sy = self.x - cam.x, self.y
        for i, (tx, ty) in enumerate(self.trail):
            a = i / len(self.trail)
            pygame.draw.circle(screen, (80 + int(a * 60), 20, 100 + int(a * 80)),
                               (int(tx - cam.x), int(ty)), int(self.radius * a))
        pygame.draw.circle(screen, (200, 100, 255), (int(sx), int(sy)), self.radius)
        pygame.draw.circle(screen, (255, 200, 255), (int(sx), int(sy)), self.radius - 2)

# --- 玩家：哥特骑士 ---
class Player:
    def __init__(self):
        self.x, self.y = 100, H - 120
        self.w, self.h = 32, 48
        self.vx = 0; self.vy = 0
        self.speed = 5; self.jump_power = -11
        self.on_ground = False
        self.jumps_left = 2; self.max_jumps = 2; self.space_held = False
        self.hp = 100; self.max_hp = 100
        self.facing = 1; self.invincible = 0
        self.attacking = False; self.attack_timer = 0; self.attack_cooldown = 15
        self.ranged_mode = False
        self.shoot_cooldown = 0; self.shoot_max_cooldown = 25
        self.mouse_angle = 0

    def update(self, keys, solids, mouse_buttons):
        self.vx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: self.vx = -self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.vx = self.speed

        space_down = keys[pygame.K_SPACE]
        if space_down and not self.space_held and self.jumps_left > 0:
            p = 0.85 if self.jumps_left == 1 else 1.0
            self.vy = self.jump_power * p; self.jumps_left -= 1; self.on_ground = False
        self.space_held = space_down

        if (keys[pygame.K_j] or (not self.ranged_mode and mouse_buttons[0])) and self.attack_timer <= 0:
            self.attacking = True; self.attack_timer = self.attack_cooldown

        self.vy += GRAVITY; self.x += self.vx
        self._collide_x(solids); self.y += self.vy
        self.on_ground = False
        self._collide_y(solids)
        self.x = max(0, min(self.x, WORLD_W - self.w))
        if self.attack_timer > 0: self.attack_timer -= 1
        else: self.attacking = False
        if self.invincible > 0: self.invincible -= 1
        if self.shoot_cooldown > 0: self.shoot_cooldown -= 1

    def _collide_x(self, solids):
        r = pygame.Rect(self.x, self.y, self.w, self.h)
        for s in solids:
            if r.colliderect(s):
                if self.vx > 0: self.x = s.left - self.w
                elif self.vx < 0: self.x = s.right
                r.x = self.x

    def _collide_y(self, solids):
        r = pygame.Rect(self.x, self.y, self.w, self.h)
        for s in solids:
            if r.colliderect(s):
                if self.vy > 0:
                    self.y = s.top - self.h; self.vy = 0
                    self.on_ground = True; self.jumps_left = self.max_jumps
                elif self.vy < 0:
                    self.y = s.bottom; self.vy = 0

    def get_rect(self): return pygame.Rect(self.x, self.y, self.w, self.h)

    def get_attack_rect(self):
        if self.facing == 1: return pygame.Rect(self.x + self.w, self.y, 80, self.h)
        return pygame.Rect(self.x - 80, self.y, 80, self.h)

    def get_shoot_pos(self):
        a = math.radians(self.mouse_angle)
        return (self.x + self.w // 2 + math.cos(a) * 20, self.y + 20 + math.sin(a) * 10)

    def update_facing_from_mouse(self, mx):
        self.facing = -1 if mx < self.x + self.w // 2 else 1

    def draw(self, cam):
        sx, sy = self.x - cam.x, self.y
        if self.invincible > 0 and self.invincible % 6 < 3: return
        f = self.facing
        if self.jumps_left == 1 and not self.on_ground:
            pygame.draw.ellipse(screen, (100, 60, 180, 80), (sx + 4, sy + self.h - 4, 24, 6), 2)
        # 披风
        cl = 20 if not self.on_ground else 16
        pygame.draw.polygon(screen, (60, 10, 20), [
            (sx + 10, sy + 12), (sx + 22, sy + 12),
            (sx + 26, sy + self.h + cl), (sx + 6, sy + self.h + cl)])
        # 腿
        pygame.draw.rect(screen, (30, 25, 35), (sx + 6, sy + 32, 8, 10))
        pygame.draw.rect(screen, (30, 25, 35), (sx + 18, sy + 32, 8, 10))
        pygame.draw.rect(screen, (50, 40, 35), (sx + 4, sy + 42, 10, 6))
        pygame.draw.rect(screen, (50, 40, 35), (sx + 18, sy + 42, 10, 6))
        # 铠甲
        pygame.draw.rect(screen, (55, 50, 65), (sx + 4, sy + 16, 24, 18))
        pygame.draw.rect(screen, (70, 65, 80), (sx + 6, sy + 18, 20, 14))
        pygame.draw.rect(screen, (160, 30, 30), (sx + 14, sy + 19, 4, 12))
        pygame.draw.rect(screen, (160, 30, 30), (sx + 10, sy + 23, 12, 4))
        # 肩甲
        pygame.draw.rect(screen, (60, 55, 70), (sx, sy + 16, 4, 6))
        pygame.draw.rect(screen, (60, 55, 70), (sx + 28, sy + 16, 4, 6))
        if self.attacking and f == 1:
            pygame.draw.rect(screen, (70, 65, 80), (sx - 2, sy + 22, 8, 4))
            pygame.draw.rect(screen, (70, 65, 80), (sx + 26, sy + 22, 8, 4))
        else:
            pygame.draw.rect(screen, (70, 65, 80), (sx, sy + 22, 4, 10))
            pygame.draw.rect(screen, (70, 65, 80), (sx + 28, sy + 22, 4, 10))
        pygame.draw.rect(screen, (40, 35, 35), (sx + 5, sy + 30, 22, 4))
        # 头盔
        pygame.draw.rect(screen, (50, 45, 60), (sx + 4, sy + 4, 24, 12))
        pygame.draw.rect(screen, (60, 55, 70), (sx + 6, sy + 2, 20, 4))
        vx = sx + 16 if f == 1 else sx + 6
        pygame.draw.rect(screen, (5, 5, 10), (vx, sy + 7, 8, 3))
        pygame.draw.circle(screen, (200, 30, 30), (sx + 22 if f == 1 else sx + 8, sy + 9), 2)
        # 剑
        if self.attacking:
            if f == 1:
                pygame.draw.rect(screen, (180, 180, 200), (sx + 32, sy + 16, 36, 3))
                pygame.draw.rect(screen, (220, 180, 60), (sx + 32, sy + 16, 36, 3), 1)
                pygame.draw.rect(screen, (140, 110, 40), (sx + 30, sy + 14, 3, 6))
            else:
                pygame.draw.rect(screen, (180, 180, 200), (sx - 36, sy + 16, 36, 3))
                pygame.draw.rect(screen, (220, 180, 60), (sx - 36, sy + 16, 36, 3), 1)
                pygame.draw.rect(screen, (140, 110, 40), (sx - 1, sy + 14, 3, 6))
        # 瞄准线（远程模式）
        if self.ranged_mode:
            a = math.radians(self.mouse_angle)
            ex = sx + self.w // 2 + math.cos(a) * 40
            ey = sy + 20 + math.sin(a) * 20
            pygame.draw.line(screen, (200, 100, 255, 100), (sx + self.w // 2, sy + 20), (ex, ey), 1)

# --- 敌人：黑暗海盗 ---
class Enemy:
    def __init__(self, x, y):
        self.x = x; self.y = y; self.w, self.h = 28, 40
        self.speed = 1.5; self.vx = self.speed; self.dir = 1
        self.hp = 30; self.max_hp = 30
        self.alive = True; self.hit_timer = 0
        self.patrol_left = x - random.randint(80, 160)
        self.patrol_right = x + random.randint(80, 160)

    def update(self, solids):
        self.x += self.vx
        r = pygame.Rect(self.x, self.y, self.w, self.h)
        for s in solids:
            if r.colliderect(s):
                if self.vx > 0: self.x = s.left - self.w; self.vx = -self.speed; self.dir = -1
                elif self.vx < 0: self.x = s.right; self.vx = self.speed; self.dir = 1
                r.x = self.x
        if self.x <= self.patrol_left: self.vx = self.speed; self.dir = 1
        if self.x >= self.patrol_right: self.vx = -self.speed; self.dir = -1
        if self.hit_timer > 0: self.hit_timer -= 1

    def draw(self, cam):
        sx, sy = self.x - cam.x, self.y; f = self.dir
        hit = self.hit_timer > 0
        # 披风
        pygame.draw.polygon(screen, (25, 20, 25), [
            (sx + 4, sy + 8), (sx + 24, sy + 8),
            (sx + 28, sy + self.h), (sx, sy + self.h)])
        # 腿
        pygame.draw.rect(screen, (30, 28, 30), (sx + 5, sy + 32, 8, 6))
        pygame.draw.rect(screen, (30, 28, 30), (sx + 15, sy + 32, 8, 6))
        pygame.draw.rect(screen, (35, 30, 25), (sx + 3, sy + 37, 10, 4))
        pygame.draw.rect(screen, (35, 30, 25), (sx + 15, sy + 37, 10, 4))
        # 身体
        bc = (80, 50, 50) if hit else (45, 40, 50)
        pygame.draw.rect(screen, bc, (sx + 3, sy + 16, 22, 16))
        pygame.draw.rect(screen, (55, 50, 60), (sx + 5, sy + 18, 18, 12))
        pygame.draw.rect(screen, (120, 30, 30), (sx + 3, sy + 28, 22, 3))
        pygame.draw.rect(screen, (160, 50, 50), (sx + 12, sy + 28, 4, 3))
        pygame.draw.rect(screen, (50, 45, 55), (sx, sy + 18, 3, 10))
        pygame.draw.rect(screen, (50, 45, 55), (sx + 25, sy + 18, 3, 10))
        # 头骨
        sc = (255, 180, 180) if hit else (200, 195, 190)
        pygame.draw.rect(screen, sc, (sx + 4, sy + 4, 20, 12))
        ex1 = sx + 12 if f == 1 else sx + 10
        ex2 = sx + 7 if f == 1 else sx + 17
        pygame.draw.rect(screen, (5, 5, 10), (ex1, sy + 6, 5, 4))
        pygame.draw.rect(screen, (5, 5, 10), (ex2, sy + 6, 5, 4))
        pygame.draw.circle(screen, (200, 30, 30), (ex1 + 2, sy + 8), 1)
        pygame.draw.rect(screen, (5, 5, 10), (sx + 8, sy + 12, 12, 2))
        # 帽
        pygame.draw.rect(screen, (20, 20, 25), (sx + 2, sy, 24, 4))
        pygame.draw.rect(screen, (20, 20, 25), (sx, sy + 2, 28, 3))
        pygame.draw.rect(screen, (180, 180, 190), (sx + 12, sy + 1, 4, 2))
        # 刀
        if f == 1:
            pygame.draw.rect(screen, (160, 160, 180), (sx + 26, sy + 20, 12, 2))
            pygame.draw.rect(screen, (160, 160, 180), (sx + 36, sy + 18, 2, 4))
        else:
            pygame.draw.rect(screen, (160, 160, 180), (sx - 10, sy + 20, 12, 2))
            pygame.draw.rect(screen, (160, 160, 180), (sx - 2, sy + 18, 2, 4))
        # 血条
        pygame.draw.rect(screen, (40, 40, 40), (sx, sy - 8, self.w, 4))
        pygame.draw.rect(screen, (180, 20, 20), (sx, sy - 8, self.w * self.hp / self.max_hp, 4))

    def get_rect(self): return pygame.Rect(self.x, self.y, self.w, self.h)

# --- 绘制地形 ---
def draw_terrain(cam):
    for g in ground_segments:
        gx, gy, gw, gh = g; sx = gx - cam.x
        pygame.draw.rect(screen, (35, 30, 40), (sx, gy + 4, gw, gh - 4))
        pygame.draw.rect(screen, (45, 38, 50), (sx, gy + 4, gw, gh - 8))
        pygame.draw.rect(screen, (25, 22, 30), (sx, gy, gw, 4))
        for i in range(gx, gx + gw, 10):
            pygame.draw.rect(screen, (35, 30, 38), (i - cam.x, gy - 3, 2, 3))
    for p in platforms:
        px, py, pw, ph = p; sx = px - cam.x
        pygame.draw.rect(screen, (45, 40, 55), (sx, py, pw, ph))
        pygame.draw.rect(screen, (35, 30, 45), (sx, py, pw, 3))
        pygame.draw.rect(screen, (55, 48, 65), (sx, py + ph - 2, pw, 2))
    # 旗帜
    fx = FLAG_X - cam.x; fy = H - 40
    pygame.draw.rect(screen, (60, 50, 45), (fx, fy - 80, 4, 80))
    pygame.draw.polygon(screen, (180, 20, 20), [(fx + 4, fy - 80), (fx + 30, fy - 66), (fx + 4, fy - 52)])
    pygame.draw.polygon(screen, (180, 180, 40), [(fx + 4, fy - 50), (fx + 30, fy - 36), (fx + 4, fy - 22)])

# --- 初始化 ---
camera = Camera(); player = Player()
enemies = [
    Enemy(500, H - 40 - 40), Enemy(1000, H - 40 - 40),
    Enemy(1500, H - 40 - 40), Enemy(2000, H - 40 - 40),
    Enemy(2600, H - 40 - 40), Enemy(3100, H - 40 - 40),
]
projectiles = []; score = 0; game_over = False; victory = False

def reset():
    global player, enemies, projectiles, score, game_over, victory, camera
    camera = Camera(); player = Player()
    enemies = [Enemy(500, H - 40 - 40), Enemy(1000, H - 40 - 40),
               Enemy(1500, H - 40 - 40), Enemy(2000, H - 40 - 40),
               Enemy(2600, H - 40 - 40), Enemy(3100, H - 40 - 40)]
    projectiles.clear(); score = 0; game_over = False; victory = False

running = True
while running:
    clock.tick(FPS)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False; pygame.quit(); sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r and (game_over or victory): reset()
        if event.type == pygame.MOUSEBUTTONDOWN and not game_over:
            if event.button == 3:
                player.ranged_mode = not player.ranged_mode
            if event.button == 1 and player.ranged_mode and player.shoot_cooldown <= 0:
                mx, my = pygame.mouse.get_pos()
                spx, spy = player.get_shoot_pos()
                dx = (mx + camera.x) - spx; dy = my - spy
                projectiles.append(Projectile(spx, spy, dx, dy))
                player.shoot_cooldown = player.shoot_max_cooldown

    keys = pygame.key.get_pressed()
    mouse_buttons = pygame.mouse.get_pressed()
    solids = get_rects()

    if not game_over:
        mx_screen, my_screen = pygame.mouse.get_pos()
        mx_world = mx_screen + camera.x
        player.update_facing_from_mouse(mx_world)
        player.mouse_angle = math.degrees(math.atan2(
            my_screen - (player.y + 20), mx_world - (player.x + player.w // 2)))
        player.update(keys, solids, mouse_buttons)

        if player.y > H + 60: game_over = True
        if player.x + player.w >= FLAG_X: victory = True; game_over = True

        if keys[pygame.K_k] and player.shoot_cooldown <= 0:
            spx, spy = player.get_shoot_pos()
            a = math.radians(player.mouse_angle)
            projectiles.append(Projectile(spx, spy, math.cos(a) * 300, math.sin(a) * 300))
            player.shoot_cooldown = player.shoot_max_cooldown

        for p in projectiles[:]:
            p.update(solids)
            if not p.alive: projectiles.remove(p); continue
            for e in enemies[:]:
                if p.get_rect().colliderect(e.get_rect()):
                    e.hp -= 15; e.hit_timer = 10
                    if e.hp <= 0: enemies.remove(e); score += 10
                    p.alive = False; projectiles.remove(p); break

        for e in enemies[:]:
            e.update(solids)
            if not e.alive: enemies.remove(e); continue
            if player.attacking and player.attack_timer > player.attack_cooldown - 5:
                if player.get_attack_rect().colliderect(e.get_rect()) and e.hit_timer <= 0:
                    e.hp -= 15; e.hit_timer = 10; e.vx = -3 * player.facing
                    if e.hp <= 0: enemies.remove(e); score += 10; continue
            if player.invincible <= 0 and player.get_rect().colliderect(e.get_rect()):
                player.hp -= 10; player.invincible = 30
                if player.hp <= 0: game_over = True

        camera.update(player)

    screen.blit(bg, (0, 0))
    draw_terrain(camera)
    for p in projectiles: p.draw(camera)
    for e in enemies: e.draw(camera)
    player.draw(camera)

    hp_c = (200, 50, 50) if player.hp < 30 else (220, 220, 220)
    screen.blit(font.render(f"HP: {player.hp}/{player.max_hp}", True, hp_c), (10, 10))
    screen.blit(font.render(f"SCORE: {score}", True, (200, 180, 220)), (W - 150, 10))
    mc = (200, 100, 255) if player.ranged_mode else (200, 200, 220)
    screen.blit(font.render(f"[{'远程' if player.ranged_mode else '近战'}]", True, mc), (W // 2 - 30, 10))
    screen.blit(font.render("左键攻击 | 右键切换 | 空格跳跃 | K射击", True, (120, 110, 140)),
                (W // 2 - 170, H - 30))

    if game_over or victory:
        msg = font_big.render("通 关！" if victory else "GAME OVER", True,
                              (255, 220, 50) if victory else (200, 50, 50))
        screen.blit(msg, (W // 2 - 90, H // 2 - 60))
        screen.blit(font.render("按 R 重新开始", True, (160, 150, 170)), (W // 2 - 70, H // 2 + 10))

    pygame.display.flip()
