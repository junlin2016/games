import pygame
import random
import math
from enum import Enum

# 初始化Pygame
pygame.init()

# 常量定义
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GAME_TITLE = "坦克大战"

# 颜色
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GRAY = (128, 128, 128)

class Direction(Enum):
    UP = 0
    DOWN = 1
    LEFT = 2
    RIGHT = 3

class Bullet:
    """子弹类"""
    def __init__(self, x, y, direction):
        self.x = x
        self.y = y
        self.direction = direction
        self.speed = 7
        self.size = 3
        self.active = True
    
    def update(self):
        if self.direction == Direction.UP:
            self.y -= self.speed
        elif self.direction == Direction.DOWN:
            self.y += self.speed
        elif self.direction == Direction.LEFT:
            self.x -= self.speed
        elif self.direction == Direction.RIGHT:
            self.x += self.speed
        
        # 检查是否超出屏幕
        if self.x < 0 or self.x > SCREEN_WIDTH or self.y < 0 or self.y > SCREEN_HEIGHT:
            self.active = False
    
    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), self.size)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, 
                          self.size * 2, self.size * 2)

class Tank:
    """坦克类"""
    def __init__(self, x, y, player=True):
        self.x = x
        self.y = y
        self.width = 30
        self.height = 30
        self.speed = 3
        self.direction = Direction.UP
        self.player = player
        self.health = 100
        self.bullets = []
        self.shoot_cooldown = 0
        self.color = BLUE if player else RED
    
    def handle_input(self, keys):
        """处理玩家输入"""
        if not self.player:
            return
        
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.direction = Direction.UP
            self.move()
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.direction = Direction.DOWN
            self.move()
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.direction = Direction.LEFT
            self.move()
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.direction = Direction.RIGHT
            self.move()
        
        # 射击
        if keys[pygame.K_SPACE]:
            self.shoot()
    
    def move(self):
        """移动坦克"""
        if self.direction == Direction.UP:
            self.y = max(self.y - self.speed, 0)
        elif self.direction == Direction.DOWN:
            self.y = min(self.y + self.speed, SCREEN_HEIGHT - self.height)
        elif self.direction == Direction.LEFT:
            self.x = max(self.x - self.speed, 0)
        elif self.direction == Direction.RIGHT:
            self.x = min(self.x + self.speed, SCREEN_WIDTH - self.width)
    
    def shoot(self):
        """发射子弹"""
        if self.shoot_cooldown <= 0:
            # 根据坦克方向计算子弹起始位置
            if self.direction == Direction.UP:
                bullet_x = self.x + self.width / 2
                bullet_y = self.y
            elif self.direction == Direction.DOWN:
                bullet_x = self.x + self.width / 2
                bullet_y = self.y + self.height
            elif self.direction == Direction.LEFT:
                bullet_x = self.x
                bullet_y = self.y + self.height / 2
            else:  # RIGHT
                bullet_x = self.x + self.width
                bullet_y = self.y + self.height / 2
            
            self.bullets.append(Bullet(bullet_x, bullet_y, self.direction))
            self.shoot_cooldown = 10
    
    def update(self):
        """更新坦克状态"""
        self.shoot_cooldown -= 1
        
        # 更新子弹
        for bullet in self.bullets:
            bullet.update()
            if not bullet.active:
                self.bullets.remove(bullet)
        
        # AI坦克的简单行为
        if not self.player:
            self.ai_behavior()
    
    def ai_behavior(self):
        """AI坦克行为"""
        if random.randint(0, 100) < 2:
            directions = [Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT]
            self.direction = random.choice(directions)
        
        if random.randint(0, 100) < 30:
            self.move()
        
        if random.randint(0, 100) < 5:
            self.shoot()
    
    def draw(self, screen):
        """绘制坦克"""
        # 绘制坦克身体
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height))
        
        # 绘制炮塔
        center_x = self.x + self.width / 2
        center_y = self.y + self.height / 2
        
        if self.direction == Direction.UP:
            pygame.draw.line(screen, self.color, (center_x, center_y), 
                            (center_x, center_y - 15), 3)
        elif self.direction == Direction.DOWN:
            pygame.draw.line(screen, self.color, (center_x, center_y), 
                            (center_x, center_y + 15), 3)
        elif self.direction == Direction.LEFT:
            pygame.draw.line(screen, self.color, (center_x, center_y), 
                            (center_x - 15, center_y), 3)
        else:  # RIGHT
            pygame.draw.line(screen, self.color, (center_x, center_y), 
                            (center_x + 15, center_y), 3)
        
        # 绘制子弹
        for bullet in self.bullets:
            bullet.draw(screen)
    
    def get_rect(self):
        """获取坦克矩形"""
        return pygame.Rect(self.x, self.y, self.width, self.height)
    
    def take_damage(self, damage):
        """受伤"""
        self.health -= damage
        return self.health <= 0

class Game:
    """游戏类"""
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(GAME_TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        
        # 创建玩家坦克
        self.player_tank = Tank(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80, player=True)
        
        # 创建敌方坦克
        self.enemy_tanks = []
        self.spawn_enemies(3)
        
        self.score = 0
        self.wave = 1
        self.enemy_spawn_timer = 0
    
    def spawn_enemies(self, count):
        """生成敌方坦克"""
        for _ in range(count):
            x = random.randint(50, SCREEN_WIDTH - 80)
            y = random.randint(50, 200)
            self.enemy_tanks.append(Tank(x, y, player=False))
    
    def handle_input(self):
        """处理输入"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
        
        keys = pygame.key.get_pressed()
        self.player_tank.handle_input(keys)
    
    def check_collisions(self):
        """检查碰撞"""
        # 检查敌方子弹与玩家的碰撞
        for enemy in self.enemy_tanks:
            for bullet in enemy.bullets[:]:
                if self.player_tank.get_rect().colliderect(bullet.get_rect()):
                    if self.player_tank.take_damage(10):
                        self.running = False
                    bullet.active = False
                    if bullet in enemy.bullets:
                        enemy.bullets.remove(bullet)
        
        # 检查玩家子弹与敌方的碰撞
        for bullet in self.player_tank.bullets[:]:
            for enemy in self.enemy_tanks[:]:
                if enemy.get_rect().colliderect(bullet.get_rect()):
                    if enemy.take_damage(10):
                        self.enemy_tanks.remove(enemy)
                        self.score += 100
                    bullet.active = False
                    if bullet in self.player_tank.bullets:
                        self.player_tank.bullets.remove(bullet)
                    break
        
        # 检查坦克碰撞
        player_rect = self.player_tank.get_rect()
        for enemy in self.enemy_tanks:
            if player_rect.colliderect(enemy.get_rect()):
                self.player_tank.take_damage(1)
    
    def update(self):
        """更新游戏状态"""
        self.player_tank.update()
        
        for enemy in self.enemy_tanks:
            enemy.update()
        
        self.check_collisions()
        
        # 生成新敌人
        if len(self.enemy_tanks) == 0:
            self.wave += 1
            self.spawn_enemies(min(3 + self.wave, 6))
    
    def draw(self):
        """绘制游戏"""
        self.screen.fill(BLACK)
        
        # 绘制玩家坦克
        self.player_tank.draw(self.screen)
        
        # 绘制敌方坦克
        for enemy in self.enemy_tanks:
            enemy.draw(self.screen)
        
        # 绘制UI
        font = pygame.font.Font(None, 36)
        score_text = font.render(f"分数: {self.score}", True, WHITE)
        wave_text = font.render(f"波数: {self.wave}", True, WHITE)
        health_text = font.render(f"血量: {self.player_tank.health}", True, WHITE)
        
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(wave_text, (10, 50))
        self.screen.blit(health_text, (10, 90))
        
        pygame.display.flip()
    
    def run(self):
        """运行游戏"""
        while self.running:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

# 修正：定义YELLOW颜色
YELLOW = (255, 255, 0)

if __name__ == "__main__":
    game = Game()
    game.run()
