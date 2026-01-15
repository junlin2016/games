import pygame
import random
import sys

# 初始化 Pygame
pygame.init()

# 游戏参数
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE
FPS = 10

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)

# 方向定义
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("贪吃蛇")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.reset_game()

    def reset_game(self):
        """重置游戏"""
        # 初始化蛇（从中间开始）
        self.snake = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.food = self.generate_food()
        self.score = 0
        self.game_over = False

    def generate_food(self):
        """生成食物"""
        while True:
            food = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
            if food not in self.snake:
                return food

    def handle_events(self):
        """处理事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP and self.direction != DOWN:
                    self.next_direction = UP
                elif event.key == pygame.K_DOWN and self.direction != UP:
                    self.next_direction = DOWN
                elif event.key == pygame.K_LEFT and self.direction != RIGHT:
                    self.next_direction = LEFT
                elif event.key == pygame.K_RIGHT and self.direction != LEFT:
                    self.next_direction = RIGHT
                elif event.key == pygame.K_r and self.game_over:
                    self.reset_game()
        return True

    def update(self):
        """更新游戏状态"""
        if self.game_over:
            return

        self.direction = self.next_direction

        # 计算蛇头的新位置
        head_x, head_y = self.snake[0]
        new_x = (head_x + self.direction[0]) % GRID_WIDTH
        new_y = (head_y + self.direction[1]) % GRID_HEIGHT

        # 检查是否撞到自己
        if (new_x, new_y) in self.snake:
            self.game_over = True
            return

        # 添加新的蛇头
        self.snake.insert(0, (new_x, new_y))

        # 检查是否吃到食物
        if (new_x, new_y) == self.food:
            self.score += 10
            self.food = self.generate_food()
        else:
            # 没有吃到食物，移除蛇尾
            self.snake.pop()

    def draw(self):
        """绘制游戏"""
        self.screen.fill(BLACK)

        # 绘制蛇
        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                # 蛇头用绿色
                pygame.draw.rect(self.screen, GREEN, (x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE))
            else:
                # 蛇身用黄色
                pygame.draw.rect(self.screen, YELLOW, (x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE))
            pygame.draw.rect(self.screen, WHITE, (x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE), 1)

        # 绘制食物
        food_x, food_y = self.food
        pygame.draw.rect(self.screen, RED, (food_x * GRID_SIZE, food_y * GRID_SIZE, GRID_SIZE, GRID_SIZE))

        # 绘制分数
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        # 如果游戏结束，显示结束信息
        if self.game_over:
            game_over_text = self.font.render("Game Over!", True, RED)
            restart_text = self.font.render("Press R to Restart", True, WHITE)
            text_rect1 = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30))
            text_rect2 = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30))
            self.screen.blit(game_over_text, text_rect1)
            self.screen.blit(restart_text, text_rect2)

        pygame.display.flip()

    def run(self):
        """运行游戏主循环"""
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = SnakeGame()
    game.run()
