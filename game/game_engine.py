import pygame
import random

class GameEngine:
    def move_left(self):
        self.player.x -= self.player_speed

    def move_right(self):
        self.player.x += self.player_speed

    def toggle_pause(self):
        self.paused = not self.paused

    def __init__(self):
        pygame.init()
        self.width = 800
        self.height = 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Gesture Dodge")

        self.clock = pygame.time.Clock()

        # Player
        self.player = pygame.Rect(350, 550, 100, 20)
        self.player_speed = 8

        # Falling objects
        self.objects = []
        self.spawn_delay = 30

        self.score = 0
        self.running = True
        self.paused = False

        self.last_gesture = None
        self.gesture_cooldown = 15  # frames
        self.cooldown_counter = 0

    def spawn_object(self):
        x = random.randint(0, self.width - 40)
        self.objects.append(pygame.Rect(x, 0, 40, 40))

    def update(self):
        for obj in self.objects:
            obj.y += 5

            if obj.colliderect(self.player):
                self.running = False

        self.objects = [obj for obj in self.objects if obj.y < self.height]
        self.score += 1

    def draw(self):
        self.screen.fill((15, 18, 30))

        # Player
        pygame.draw.rect(self.screen, (0, 255, 150), self.player)

        # Objects
        for obj in self.objects:
            pygame.draw.rect(self.screen, (255, 70, 70), obj)

        # Score
        font = pygame.font.SysFont("Arial", 28)
        score_text = font.render(f"Score: {self.score}", True, (255,255,255))
        self.screen.blit(score_text, (20, 20))

        pygame.display.update()

    def run(self, gesture_engine):
        frame_count = 0

        while self.running:
            self.clock.tick(30)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            gesture = gesture_engine.detect_gesture()

            if gesture == "palm":
                self.move_left()

            elif gesture == "fist":
                self.move_right()

            elif gesture == "point":
                self.toggle_pause()

            # Keep inside screen
            self.player.x = max(0, min(self.width - self.player.width, self.player.x))

            if not self.paused:
                frame_count += 1
                if frame_count % self.spawn_delay == 0:
                    self.spawn_object()

                self.update()

            self.draw()

        pygame.quit()