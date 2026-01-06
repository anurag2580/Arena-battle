import pygame
import sys

# --- Configuration ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (200, 0, 0)
BLUE = (0, 0, 200)
YELLOW = (255, 255, 0)
GRAY = (50, 50, 50)

# Player Settings
PLAYER_SIZE = 50
SPEED = 5
JUMP_POWER = 15
GRAVITY = 0.8
ATTACK_DURATION = 10  # Frames the attack visual lasts

class Fighter:
    def __init__(self, x, y, color, controls):
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        self.color = color
        self.vel_y = 0
        self.controls = controls # Dictionary of keys {left, right, jump, attack}
        self.is_jumping = False
        self.is_attacking = False
        self.attack_timer = 0
        self.facing_right = True # Direction facing

    def move(self, keys):
        dx = 0
        dy = 0

        # Movement
        if keys[self.controls['left']]:
            dx = -SPEED
            self.facing_right = False
        if keys[self.controls['right']]:
            dx = SPEED
            self.facing_right = True

        # Jumping
        if keys[self.controls['jump']] and not self.is_jumping:
            self.vel_y = -JUMP_POWER
            self.is_jumping = True

        # Gravity
        self.vel_y += GRAVITY
        dy += self.vel_y

        # Floor Collision (Simple Physics)
        if self.rect.y + dy + PLAYER_SIZE > SCREEN_HEIGHT - 50: # -50 is floor height
            self.rect.y = SCREEN_HEIGHT - 50 - PLAYER_SIZE
            self.vel_y = 0
            self.is_jumping = False
            dy = 0
        
        self.rect.x += dx
        self.rect.y += dy

        # Screen Boundaries
        if self.rect.left < 0: self.rect.left = 0
        if self.rect.right > SCREEN_WIDTH: self.rect.right = SCREEN_WIDTH

    def attack(self, keys):
        if keys[self.controls['attack']]:
            self.is_attacking = True
            self.attack_timer = ATTACK_DURATION

    def update(self):
        # Handle attack cooldown/animation
        if self.is_attacking:
            self.attack_timer -= 1
            if self.attack_timer <= 0:
                self.is_attacking = False

    def draw(self, surface):
        # Draw the main body
        pygame.draw.rect(surface, self.color, self.rect)

        # Draw Attack Visual (A yellow "fist" rectangle)
        if self.is_attacking:
            attack_rect = pygame.Rect(0, 0, 30, 20)
            if self.facing_right:
                attack_rect.midleft = self.rect.midright
            else:
                attack_rect.midright = self.rect.midleft
            pygame.draw.rect(surface, YELLOW, attack_rect)

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Arcade Fight Concept - Motion Demo")
    clock = pygame.time.Clock()

    # Define Controls
    p1_controls = {'left': pygame.K_a, 'right': pygame.K_d, 'jump': pygame.K_w, 'attack': pygame.K_SPACE}
    p2_controls = {'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'jump': pygame.K_UP, 'attack': pygame.K_RETURN}

    # Create Fighters
    fighter1 = Fighter(200, 400, RED, p1_controls)
    fighter2 = Fighter(550, 400, BLUE, p2_controls)
    
    # Ensure they face each other at start
    fighter2.facing_right = False

    running = True
    while running:
        clock.tick(FPS)
        
        # 1. Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()

        # 2. Update
        fighter1.move(keys)
        fighter1.attack(keys)
        fighter1.update()

        fighter2.move(keys)
        fighter2.attack(keys)
        fighter2.update()

        # 3. Draw
        screen.fill(BLACK) # Background
        
        # Draw Floor
        pygame.draw.rect(screen, GRAY, (0, SCREEN_HEIGHT - 50, SCREEN_WIDTH, 50))
        
        # Draw Fighters
        fighter1.draw(screen)
        fighter2.draw(screen)
        
        # Draw Instructions
        font = pygame.font.SysFont(None, 24)
        img = font.render('P1: WASD + Space  |  P2: Arrows + Enter', True, WHITE)
        screen.blit(img, (20, 20))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()