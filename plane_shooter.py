import pygame
import random
import sys
import os
import math
import wave
import struct

# 简单的飞机大战（单人）
# 控制：方向键或 WASD 移动，空格射击，R 重启

pygame.init()

SCREEN_WIDTH = 480
SCREEN_HEIGHT = 640
FPS = 60
PLAYER_MAX_HP = 10

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("飞机大战")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)

# 贴图 (程序生成的占位图 或 外部资源)
PLAYER_IMG = None
ENEMY_IMG = None
BULLET_IMG = None
ENEMY_BULLET_IMG = None
ENEMY_IMGS = {}
BULLET_IMG = None
ENEMY_BULLET_IMG = None
POWERUP_IMG = None
BACKGROUND_IMG = None
STARFIELD = None
background_offset = 0.0
BACKGROUND_SPEED = 1.0
POWERUP_DURATION = 300  # frames

ASSET_DIR = os.path.join(os.path.dirname(__file__), "assets")

# 声音对象
SND_SHOOT = None
SND_EXPLODE = None
SND_ENEMY_SHOOT = None

def generate_sound_wav(path, freq=440.0, duration=0.2, volume=0.5, sample_rate=44100):
    n_samples = int(sample_rate * duration)
    amp = int(32767 * volume)
    data = bytearray()
    for i in range(n_samples):
        t = float(i) / sample_rate
        # 简单包络（快速衰减）
        env = (1.0 - t / duration)
        sample = amp * env * math.sin(2.0 * math.pi * freq * t)
        packed = struct.pack('<h', int(sample))
        data.extend(packed)
    # 写入 mono 16-bit WAV
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(data))

def ensure_sounds():
    global SND_SHOOT, SND_EXPLODE, SND_ENEMY_SHOOT
    try:
        if not os.path.isdir(ASSET_DIR):
            os.makedirs(ASSET_DIR, exist_ok=True)
        s_shoot = os.path.join(ASSET_DIR, 'sfx_shoot.wav')
        s_explode = os.path.join(ASSET_DIR, 'sfx_explode.wav')
        s_e_shoot = os.path.join(ASSET_DIR, 'sfx_enemy_shoot.wav')
        # 仅在不存在时生成
        if not os.path.exists(s_shoot):
            generate_sound_wav(s_shoot, freq=900.0, duration=0.12, volume=0.7)
        if not os.path.exists(s_explode):
            # 爆炸用低频短促噪声（合成为多频叠加）
            generate_sound_wav(s_explode, freq=120.0, duration=0.35, volume=0.9)
        if not os.path.exists(s_e_shoot):
            generate_sound_wav(s_e_shoot, freq=520.0, duration=0.16, volume=0.7)

        try:
            pygame.mixer.init()
        except Exception:
            pass

        if os.path.exists(s_shoot):
            SND_SHOOT = pygame.mixer.Sound(s_shoot)
        if os.path.exists(s_explode):
            SND_EXPLODE = pygame.mixer.Sound(s_explode)
        if os.path.exists(s_e_shoot):
            SND_ENEMY_SHOOT = pygame.mixer.Sound(s_e_shoot)
    except Exception:
        SND_SHOOT = SND_EXPLODE = SND_ENEMY_SHOOT = None

def generate_music_wav(path, duration=8.0, sample_rate=44100):
    # 生成一个简单的循环背景乐（和弦 + 轻微琶音）
    n_samples = int(sample_rate * duration)
    data = bytearray()
    amp = 12000
    # 和弦基础频率（A4 和弦进行）
    chord_freqs = [220.0, 277.18, 329.63]  # A3, C#4, E4
    arp_notes = [440.0, 554.37, 659.25, 880.0]
    for i in range(n_samples):
        t = float(i) / sample_rate
        # 基础 pad：几个低频叠加
        pad = 0.0
        for f in chord_freqs:
            pad += 0.25 * math.sin(2.0 * math.pi * f * t)
        # 轻微移动的高频成分
        pad += 0.12 * math.sin(2.0 * math.pi * (chord_freqs[1] * 2.0) * t)

        # 简单琶音：按小节切换音符
        beat = int((t * 2.0) % len(arp_notes))
        arp = 0.2 * math.sin(2.0 * math.pi * arp_notes[beat] * t) * (0.5 + 0.5 * math.sin(0.5 * math.pi * t))

        sample = amp * (pad + arp)
        # 软限制
        if sample > 32767:
            sample = 32767
        if sample < -32768:
            sample = -32768
        data.extend(struct.pack('<h', int(sample)))

    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(data))

def ensure_music():
    try:
        music_path = os.path.join(ASSET_DIR, 'music_loop.wav')
        if not os.path.isdir(ASSET_DIR):
            os.makedirs(ASSET_DIR, exist_ok=True)
        if not os.path.exists(music_path):
            generate_music_wav(music_path, duration=8.0)
        try:
            pygame.mixer.init()
        except Exception:
            pass
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.set_volume(0.35)
        pygame.mixer.music.play(-1)
    except Exception:
        pass

def create_assets():
    global PLAYER_IMG, ENEMY_IMG, BULLET_IMG, ENEMY_BULLET_IMG, ENEMY_IMGS
    # 更漂亮的程序生成贴图：使用多层半透明实现发光、高光和轮廓
    def draw_glow(surf, color, center, max_r):
        for r in range(max_r, 0, -1):
            a = int(80 * (r / max_r))
            col = (color[0], color[1], color[2], a)
            tmp = pygame.Surface((max_r * 2, max_r * 2), pygame.SRCALPHA)
            pygame.draw.circle(tmp, col, (max_r, max_r), r)
            surf.blit(tmp, (center[0] - max_r, center[1] - max_r), special_flags=pygame.BLEND_PREMULTIPLIED)

    # 玩家飞机贴图（稍大以便有光晕）
    PLAYER_IMG = pygame.Surface((56, 56), pygame.SRCALPHA)
    cx, cy = 28, 30
    draw_glow(PLAYER_IMG, (30, 200, 30), (cx, cy), 20)
    # 机身主形状（三角形）
    pygame.draw.polygon(PLAYER_IMG, (40, 180, 40), [(cx, cy - 18), (cx - 14, cy + 12), (cx + 14, cy + 12)])
    # 中央舱和高光
    pygame.draw.rect(PLAYER_IMG, (20, 120, 20), (cx - 8, cy - 2, 16, 10), border_radius=4)
    pygame.draw.polygon(PLAYER_IMG, (220, 255, 220, 120), [(cx, cy - 12), (cx - 6, cy + 6), (cx + 6, cy + 6)])

    # 敌机贴图：生成 small/medium/large 三种变体
    ENEMY_IMGS = {}
    # small
    s_img = pygame.Surface((34, 24), pygame.SRCALPHA)
    scx, scy = 17, 12
    draw_glow(s_img, (200, 80, 80), (scx, scy), 12)
    pygame.draw.rect(s_img, (200, 50, 50), (2, 6, 30, 12), border_radius=6)
    pygame.draw.circle(s_img, (40, 40, 120), (scx, scy - 2), 3)
    ENEMY_IMGS['small'] = s_img
    # medium
    m_img = pygame.Surface((48, 34), pygame.SRCALPHA)
    mcx, mcy = 24, 17
    draw_glow(m_img, (200, 60, 60), (mcx, mcy), 16)
    pygame.draw.rect(m_img, (200, 50, 50), (2, 6, 44, 22), border_radius=6)
    pygame.draw.rect(m_img, (240, 140, 140), (8, 8, 32, 8), border_radius=3)
    pygame.draw.circle(m_img, (40, 40, 120), (mcx, mcy - 2), 4)
    ENEMY_IMGS['medium'] = m_img
    # large
    l_img = pygame.Surface((72, 52), pygame.SRCALPHA)
    lcx, lcy = 36, 26
    draw_glow(l_img, (180, 40, 40), (lcx, lcy), 20)
    pygame.draw.rect(l_img, (160, 40, 40), (4, 8, 64, 36), border_radius=8)
    pygame.draw.rect(l_img, (220, 120, 120), (12, 12, 48, 12), border_radius=6)
    pygame.draw.circle(l_img, (30, 30, 100), (lcx, lcy - 6), 6)
    ENEMY_IMGS['large'] = l_img

    # 玩家子弹贴图（发光）
    BULLET_IMG = pygame.Surface((8, 16), pygame.SRCALPHA)
    draw_glow(BULLET_IMG, (255, 230, 80), (4, 8), 6)
    pygame.draw.rect(BULLET_IMG, (255, 220, 80), (2, 2, 4, 12), border_radius=2)

    # 敌方子弹贴图
    ENEMY_BULLET_IMG = pygame.Surface((8, 14), pygame.SRCALPHA)
    draw_glow(ENEMY_BULLET_IMG, (240, 60, 60), (4, 7), 6)
    pygame.draw.rect(ENEMY_BULLET_IMG, (230, 70, 70), (2, 1, 4, 12), border_radius=2)

def create_starfield():
    global STARFIELD
    w = SCREEN_WIDTH
    h = SCREEN_HEIGHT * 2
    STARFIELD = pygame.Surface((w, h), pygame.SRCALPHA)
    STARFIELD.fill((10, 10, 20))
    # 随机生成星星群和少量云雾
    for i in range(300):
        x = random.randint(0, w - 1)
        y = random.randint(0, h - 1)
        r = random.choice([1, 1, 2])
        bright = random.randint(140, 255)
        color = (bright, bright, bright)
        pygame.draw.circle(STARFIELD, color, (x, y), r)
    # 添加柔和的大块云状颜色
    for cx in range(5):
        gx = random.randint(0, w)
        gy = random.randint(0, h)
        rr = random.randint(80, 160)
        grad = pygame.Surface((rr*2, rr*2), pygame.SRCALPHA)
        for r in range(rr, 0, -1):
            a = int(10 * (1 - r/rr))
            pygame.draw.circle(grad, (30, 40, 80, a), (rr, rr), r)
        STARFIELD.blit(grad, (gx-rr, gy-rr), special_flags=pygame.BLEND_RGBA_ADD)

def load_external_assets():
    global PLAYER_IMG, ENEMY_IMG, BULLET_IMG, ENEMY_BULLET_IMG, BACKGROUND_IMG, ENEMY_IMGS
    try:
        if not os.path.isdir(ASSET_DIR):
            return False
        p = os.path.join(ASSET_DIR, "player.png")
        e = os.path.join(ASSET_DIR, "enemy.png")
        e_s = os.path.join(ASSET_DIR, "enemy_small.png")
        e_m = os.path.join(ASSET_DIR, "enemy_medium.png")
        e_l = os.path.join(ASSET_DIR, "enemy_large.png")
        b = os.path.join(ASSET_DIR, "bullet.png")
        eb = os.path.join(ASSET_DIR, "enemy_bullet.png")
        bg = os.path.join(ASSET_DIR, "background.png")
        PLAYER_IMG = pygame.image.load(p).convert_alpha() if os.path.exists(p) else None
        ENEMY_IMG = pygame.image.load(e).convert_alpha() if os.path.exists(e) else None
        BULLET_IMG = pygame.image.load(b).convert_alpha() if os.path.exists(b) else None
        ENEMY_BULLET_IMG = pygame.image.load(eb).convert_alpha() if os.path.exists(eb) else None
        BACKGROUND_IMG = pygame.image.load(bg).convert_alpha() if os.path.exists(bg) else None
        # per-type enemy images override procedural ones if present
        if os.path.exists(e_s):
            ENEMY_IMGS['small'] = pygame.image.load(e_s).convert_alpha()
        if os.path.exists(e_m):
            ENEMY_IMGS['medium'] = pygame.image.load(e_m).convert_alpha()
        if os.path.exists(e_l):
            ENEMY_IMGS['large'] = pygame.image.load(e_l).convert_alpha()
        # if at least one asset loaded, consider success
        return any([PLAYER_IMG, ENEMY_IMG, BULLET_IMG, ENEMY_BULLET_IMG, BACKGROUND_IMG] + list(ENEMY_IMGS.values()))
    except Exception:
        return False

# 尝试加载 assets 目录下的贴图；没有则用程序生成的占位图
if not load_external_assets():
    create_assets()

# 生成并加载运行时音效（如果 assets 中已有则直接加载）
ensure_sounds()
ensure_music()
# 如果没有背景贴图，则生成程序星空背景
if BACKGROUND_IMG is None:
    create_starfield()

class Player:
    def __init__(self):
        self.width = 40
        self.height = 30
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT - 80
        self.speed = 5
        self.rect = pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)
        self.cooldown = 0
        self.cooldown_max = 12
        self.hp = PLAYER_MAX_HP
        self.powerup_timer = 0
        # 武器模式：normal, laser, multi
        self.weapon_mode = 'normal'
        self.weapon_timer = 0

    def take_damage(self, amount=1):
        self.hp -= amount
        if self.hp < 0:
            self.hp = 0

    def apply_powerup(self):
        self.powerup_timer = POWERUP_DURATION

    def is_enhanced(self):
        return self.powerup_timer > 0
    
    def apply_heal(self, amount=3):
        self.hp = min(self.hp + amount, PLAYER_MAX_HP)
    
    def set_weapon_mode(self, mode):
        self.weapon_mode = mode
        self.weapon_timer = POWERUP_DURATION

    def handle_input(self, keys):
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy = -self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy = self.speed
        self.move(dx, dy)

    def move(self, dx, dy):
        self.rect.x += dx
        self.rect.y += dy
        # 限制边界
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > SCREEN_WIDTH:
            self.rect.right = SCREEN_WIDTH
        if self.rect.top < 0:
            self.rect.top = 0
        if self.rect.bottom > SCREEN_HEIGHT:
            self.rect.bottom = SCREEN_HEIGHT

    def update(self):
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.powerup_timer > 0:
            self.powerup_timer -= 1
        if self.weapon_timer > 0:
            self.weapon_timer -= 1
        else:
            self.weapon_mode = 'normal'

    def can_shoot(self):
        return self.cooldown == 0

    def shoot(self):
        self.cooldown = self.cooldown_max
        bx = self.rect.centerx
        by = self.rect.top
        enhanced = self.is_enhanced()
        bullets = []
        
        if self.weapon_mode == 'laser':
            # 激光炮：中间一发大子弹
            bullets.append(Bullet(bx, by, -12, "player", enhanced=True, bullet_type='laser'))
        elif self.weapon_mode == 'multi':
            # 多束子弹：三发扇形
            bullets.append(Bullet(bx - 15, by, -8, "player", enhanced=enhanced, bullet_type='normal'))
            bullets.append(Bullet(bx, by, -10, "player", enhanced=enhanced, bullet_type='normal'))
            bullets.append(Bullet(bx + 15, by, -8, "player", enhanced=enhanced, bullet_type='normal'))
        else:
            # 普通：单发
            bullets.append(Bullet(bx, by, -8, "player", enhanced=enhanced, bullet_type='normal'))
        
        return bullets

    def draw(self, surface):
        # 使用贴图居中绘制
        if PLAYER_IMG:
            img_rect = PLAYER_IMG.get_rect(center=self.rect.center)
            surface.blit(PLAYER_IMG, img_rect)
        else:
            pygame.draw.rect(surface, GREEN, self.rect)

class Bullet:
    def __init__(self, x, y, vy, owner, enhanced=False, bullet_type='normal'):
        self.x = x
        self.y = y
        self.vy = vy
        self.owner = owner
        self.enhanced = enhanced
        self.bullet_type = bullet_type  # 'normal', 'laser'
        # 激光子弹更大
        if bullet_type == 'laser':
            size = 20
        elif enhanced:
            size = 14
        else:
            size = 8
        self.rect = pygame.Rect(x - size//2, y - (size + 6)//2, size, size + 6)

    def update(self):
        self.y += self.vy
        self.rect.y = int(self.y)

    def draw(self, surface):
        if self.owner == "player":
            if self.bullet_type == 'laser':
                # 激光炮：蓝色粗线+发光
                pygame.draw.line(surface, (100, 200, 255), (int(self.x), int(self.y) - 20), (int(self.x), int(self.y) + 10), 6)
                pygame.draw.line(surface, (150, 220, 255), (int(self.x), int(self.y) - 20), (int(self.x), int(self.y) + 10), 3)
            elif self.enhanced:
                # Enhanced: 金色发光
                pygame.draw.circle(surface, (255, 255, 100), (int(self.x), int(self.y)), 8)
                pygame.draw.circle(surface, (255, 200, 50), (int(self.x), int(self.y)), 6)
                pygame.draw.rect(surface, (255, 220, 80), (int(self.x) - 3, int(self.y) - 8, 6, 16), border_radius=3)
            elif BULLET_IMG:
                img_rect = BULLET_IMG.get_rect(center=self.rect.center)
                surface.blit(BULLET_IMG, img_rect)
            else:
                pygame.draw.rect(surface, YELLOW, self.rect)
        elif self.owner == "enemy":
            if ENEMY_BULLET_IMG:
                img_rect = ENEMY_BULLET_IMG.get_rect(center=self.rect.center)
                surface.blit(ENEMY_BULLET_IMG, img_rect)
            else:
                pygame.draw.rect(surface, RED, self.rect)

    def off_screen(self):
        return self.y < -20 or self.y > SCREEN_HEIGHT + 20

class PowerUp:
    TYPES = ['heal', 'laser', 'multi']  # 回血、激光、多束
    TYPE_COLORS = {
        'heal': (0, 255, 0),
        'laser': (100, 200, 255),
        'multi': (200, 100, 255)
    }
    TYPE_NAMES = {
        'heal': '⚕',
        'laser': '⚡',
        'multi': '❋'
    }

    def __init__(self, x, y, ptype='heal'):
        self.x = x
        self.y = y
        self.ptype = ptype if ptype in self.TYPES else random.choice(self.TYPES)
        self.width = 20
        self.height = 20
        self.rect = pygame.Rect(x - self.width//2, y - self.height//2, self.width, self.height)
        self.vy = 2
        self.lifetime = 300

    def update(self):
        self.y += self.vy
        self.rect.y = int(self.y)
        self.lifetime -= 1

    def draw(self, surface):
        color = self.TYPE_COLORS.get(self.ptype, (255, 200, 0))
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), 12)
        pygame.draw.circle(surface, tuple(min(c + 50, 255) for c in color), (int(self.x), int(self.y)), 8)
        pygame.draw.circle(surface, (255, 255, 255), self.rect.center, 4)

    def off_screen(self):
        return self.lifetime <= 0 or self.rect.top > SCREEN_HEIGHT

class Enemy:
    def __init__(self, x, y, vx, vy, etype='small'):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.type = etype
        # type-specific stats
        if etype == 'small':
            self.width = 34
            self.height = 24
            self.max_hp = 1
            self.score_value = 100
        elif etype == 'medium':
            self.width = 48
            self.height = 34
            self.max_hp = 3
            self.score_value = 300
        else:
            self.width = 72
            self.height = 52
            self.max_hp = 6
            self.score_value = 700
        self.hp = self.max_hp
        self.rect = pygame.Rect(x - self.width//2, y - self.height//2, self.width, self.height)
        self.shoot_timer = random.randint(60, 180)
        # pick image for this enemy
        self.img = None
        if ENEMY_IMGS and etype in ENEMY_IMGS:
            self.img = ENEMY_IMGS[etype]
        elif ENEMY_IMG is not None:
            self.img = ENEMY_IMG

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.rect.x = int(self.x - self.width//2)
        self.rect.y = int(self.y - self.height//2)
        if self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
            self.vx = -self.vx

        if self.shoot_timer > 0:
            self.shoot_timer -= 1

    def can_shoot(self):
        return self.shoot_timer == 0

    def shoot(self):
        self.shoot_timer = random.randint(90, 240)
        return Bullet(self.rect.centerx, self.rect.bottom + 6, 4, "enemy")

    def draw(self, surface):
        if self.img:
            try:
                img = pygame.transform.smoothscale(self.img, (self.width, self.height))
                surface.blit(img, self.rect.topleft)
            except Exception:
                surface.blit(self.img, self.rect.topleft)
        else:
            pygame.draw.rect(surface, RED, self.rect)
        # 生命条（总是显示）
        bar_w = self.width
        bar_h = 6
        bar_x = self.rect.left
        bar_y = self.rect.top - 10
        pygame.draw.rect(surface, (50, 50, 50), (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2))
        pygame.draw.rect(surface, (120, 0, 0), (bar_x, bar_y, bar_w, bar_h))
        if self.hp > 0:
            fill_w = int(bar_w * (self.hp / self.max_hp))
            pygame.draw.rect(surface, (0, 200, 0), (bar_x, bar_y, fill_w, bar_h))

    def off_screen(self):
        return self.rect.top > SCREEN_HEIGHT + 50

def spawn_enemy(wave):
    # 随着 wave 增加，选择更强敌人概率提高
    x = random.randint(20, SCREEN_WIDTH - 20)
    y = random.randint(-140, -40)
    # probabilities
    base_small = max(0.5 - wave * 0.02, 0.2)
    base_medium = min(0.35 + wave * 0.015, 0.6)
    base_large = 1.0 - (base_small + base_medium)
    r = random.random()
    if r < base_small:
        etype = 'small'
    elif r < base_small + base_medium:
        etype = 'medium'
    else:
        etype = 'large'
    # speed varies by type
    if etype == 'small':
        vx = random.choice([-1, 0, 1]) * (1.5 + wave * 0.03)
        vy = 1.5 + wave * 0.02 + random.random() * 0.6
    elif etype == 'medium':
        vx = random.choice([-1, 0, 1]) * (1.0 + wave * 0.03)
        vy = 1.1 + wave * 0.02 + random.random() * 0.4
    else:
        vx = random.choice([-1, 0, 1]) * (0.6 + wave * 0.02)
        vy = 0.7 + wave * 0.01 + random.random() * 0.3
    return Enemy(x, y, vx, vy, etype)

def draw_text(surface, text, x, y, color=WHITE):
    txt = font.render(text, True, color)
    surface.blit(txt, (x, y))

def main():
    player = Player()
    bullets = []
    enemies = []
    powerups = []
    enemy_spawn_timer = 60
    score = 0
    wave = 0
    game_over = False
    # 本地滚动偏移，避免在函数中意外绑定模块变量
    background_offset = 0.0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and not game_over:
                    if player.can_shoot():
                        new_bullets = player.shoot()
                        bullets.extend(new_bullets)
                        if SND_SHOOT:
                            try:
                                SND_SHOOT.play()
                            except Exception:
                                pass
                if event.key == pygame.K_r and game_over:
                    # 重启
                    player = Player()
                    bullets = []
                    enemies = []
                    powerups = []
                    enemy_spawn_timer = 60
                    score = 0
                    wave = 0
                    game_over = False

        keys = pygame.key.get_pressed()
        if not game_over:
            player.handle_input(keys)
            player.update()

            # 敌人生成
            enemy_spawn_timer -= 1
            if enemy_spawn_timer <= 0:
                enemies.append(spawn_enemy(wave))
                enemy_spawn_timer = max(20, 60 - wave)

            # 更新子弹
            for b in bullets[:]:
                b.update()
                if b.off_screen():
                    bullets.remove(b)

            # 更新敌人
            for e in enemies[:]:
                e.update()
                if e.can_shoot():
                        bullets.append(e.shoot())
                        if SND_ENEMY_SHOOT:
                            try:
                                SND_ENEMY_SHOOT.play()
                            except Exception:
                                pass
                if e.off_screen():
                    enemies.remove(e)

            # 更新奖励
            for p in powerups[:]:
                p.update()
                if p.off_screen():
                    powerups.remove(p)

            # 碰撞检测：玩家子弹击中敌人
            for b in bullets[:]:
                if b.owner == "player":
                    for e in enemies[:]:
                        if b.rect.colliderect(e.rect):
                            e.hp -= 1
                            if b in bullets:
                                bullets.remove(b)
                            if e.hp <= 0:
                                enemies.remove(e)
                                score += e.score_value
                                # 30% 概率掉落奖励
                                if random.random() < 0.3:
                                    ptype = random.choices(
                                        ['heal', 'laser', 'multi'],
                                        weights=[0.5, 0.25, 0.25]
                                    )[0]
                                    powerups.append(PowerUp(e.rect.centerx, e.rect.centery, ptype))
                                if SND_EXPLODE:
                                    try:
                                        SND_EXPLODE.play()
                                    except Exception:
                                        pass
                            break

            # 敌人或敌方子弹击中玩家
                for e in enemies[:]:
                    if e.rect.colliderect(player.rect):
                        player.take_damage(1)
                        if SND_EXPLODE:
                            try:
                                SND_EXPLODE.play()
                            except Exception:
                                pass
                        # 推开敌人（避免持续碰撞）
                        try:
                            enemies.remove(e)
                        except ValueError:
                            pass
                        if player.hp <= 0:
                            game_over = True
                for b in bullets[:]:
                    if b.owner == "enemy" and b.rect.colliderect(player.rect):
                        player.take_damage(1)
                        try:
                            bullets.remove(b)
                        except ValueError:
                            pass
                        if SND_EXPLODE:
                            try:
                                SND_EXPLODE.play()
                            except Exception:
                                pass
                        if player.hp <= 0:
                            game_over = True

            # 玩家与奖励碰撞
            for p in powerups[:]:
                if p.rect.colliderect(player.rect):
                    if p.ptype == 'heal':
                        player.apply_heal(3)
                    elif p.ptype == 'laser':
                        player.set_weapon_mode('laser')
                    elif p.ptype == 'multi':
                        player.set_weapon_mode('multi')
                    powerups.remove(p)
            wave = score // 500

        # 绘制可滚动背景（外部图片或程序生成）
        if BACKGROUND_IMG:
            # 将背景缩放到屏幕高度并循环绘制
            bg_scaled = pygame.transform.smoothscale(BACKGROUND_IMG, (SCREEN_WIDTH, SCREEN_HEIGHT))
            y = int(background_offset) % SCREEN_HEIGHT
            screen.blit(bg_scaled, (0, y - SCREEN_HEIGHT))
            screen.blit(bg_scaled, (0, y))
            background_offset += BACKGROUND_SPEED
        else:
            # 使用 STARFIELD（高为 SCREEN_HEIGHT*2），按 SCREEN_HEIGHT 循环
            y = int(background_offset) % SCREEN_HEIGHT
            screen.blit(STARFIELD, (0, y - SCREEN_HEIGHT))
            screen.blit(STARFIELD, (0, y))
            background_offset += BACKGROUND_SPEED
        for b in bullets:
            b.draw(screen)
        for e in enemies:
            e.draw(screen)
        for p in powerups:
            p.draw(screen)
        player.draw(screen)

        draw_text(screen, f"Score: {score}", 10, 10)
        draw_text(screen, f"Wave: {wave}", SCREEN_WIDTH - 120, 10)
        # 玩家血条
        hp_bar_x = 10
        hp_bar_y = 40
        hp_bar_w = 200
        hp_bar_h = 12
        pygame.draw.rect(screen, (60, 60, 60), (hp_bar_x - 2, hp_bar_y - 2, hp_bar_w + 4, hp_bar_h + 4))
        pygame.draw.rect(screen, (120, 0, 0), (hp_bar_x, hp_bar_y, hp_bar_w, hp_bar_h))
        cur_w = int(hp_bar_w * (player.hp / PLAYER_MAX_HP))
        if cur_w > 0:
            pygame.draw.rect(screen, (0, 200, 0), (hp_bar_x, hp_bar_y, cur_w, hp_bar_h))
        draw_text(screen, f"HP: {player.hp}/{PLAYER_MAX_HP}", hp_bar_x + hp_bar_w + 8, hp_bar_y - 2)
        
        # 增强状态指示
        if player.is_enhanced():
            remaining = player.powerup_timer
            bar_pct = remaining / POWERUP_DURATION
            pygame.draw.rect(screen, (40, 40, 60), (SCREEN_WIDTH - 210, 40, 200, 12))
            pygame.draw.rect(screen, (255, 200, 0), (SCREEN_WIDTH - 210, 40, int(200 * bar_pct), 12))
            draw_text(screen, "ENHANCED", SCREEN_WIDTH - 210, 10, (255, 200, 0))
        
        # 武器模式指示
        if player.weapon_mode != 'normal':
            mode_str = "LASER" if player.weapon_mode == 'laser' else "MULTI"
            mode_color = (100, 200, 255) if player.weapon_mode == 'laser' else (200, 100, 255)
            remaining = player.weapon_timer
            bar_pct = remaining / POWERUP_DURATION
            pygame.draw.rect(screen, (40, 40, 60), (SCREEN_WIDTH - 210, 60, 200, 12))
            pygame.draw.rect(screen, mode_color, (SCREEN_WIDTH - 210, 60, int(200 * bar_pct), 12))
            draw_text(screen, mode_str, SCREEN_WIDTH - 210, 30, mode_color)

        if game_over:
            go = font.render("GAME OVER", True, RED)
            info = font.render("Press R to Restart", True, WHITE)
            r1 = go.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 20))
            r2 = info.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 20))
            screen.blit(go, r1)
            screen.blit(info, r2)

        pygame.display.flip()
        clock.tick(FPS)

if __name__ == '__main__':
    main()
