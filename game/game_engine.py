import pygame
import random
import math
 
 
# ─────────────────────────────────────────────
#  Colour palette
# ─────────────────────────────────────────────
BG_DARK       = (10, 12, 24)
BG_MID        = (15, 18, 36)
ACCENT_GREEN  = (0, 255, 150)
ACCENT_CORAL  = (255, 90, 80)
ACCENT_YELLOW = (255, 220, 60)
ACCENT_BLUE   = (80, 160, 255)
WHITE         = (255, 255, 255)
GREY          = (160, 160, 180)
DIM           = (60, 65, 90)
OVERLAY       = (10, 12, 24, 210)      # used via a Surface with alpha
 
 
# ─────────────────────────────────────────────
#  Tiny drawing helpers
# ─────────────────────────────────────────────
def _text(surface, txt, font, colour, cx, cy):
    """Blit centred text."""
    s = font.render(txt, True, colour)
    surface.blit(s, s.get_rect(center=(cx, cy)))
 
 
def _pill_button(surface, label, font, rect, colour, text_col=BG_DARK):
    """Rounded filled button."""
    pygame.draw.rect(surface, colour, rect, border_radius=14)
    _text(surface, label, font, text_col, rect.centerx, rect.centery)
 
 
def _outlined_pill(surface, label, font, rect, colour):
    """Outlined (hollow) rounded button."""
    pygame.draw.rect(surface, colour, rect, width=2, border_radius=14)
    _text(surface, label, font, colour, rect.centerx, rect.centery)
 
 
def _glow_rect(surface, colour, rect, radius=10, alpha=80):
    """Draw a softly glowing rect behind a solid one (cheap glow)."""
    glow = pygame.Surface((rect.w + radius * 2, rect.h + radius * 2), pygame.SRCALPHA)
    r = pygame.Rect(0, 0, rect.w + radius * 2, rect.h + radius * 2)
    pygame.draw.rect(glow, (*colour, alpha), r, border_radius=radius + 6)
    surface.blit(glow, (rect.x - radius, rect.y - radius))
 
 
def _particle_burst(particles, cx, cy, colour, count=18):
    for _ in range(count):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 7)
        lifetime = random.randint(20, 45)
        particles.append({
            "x": cx, "y": cy,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": lifetime, "max_life": lifetime,
            "colour": colour,
            "size": random.randint(3, 7),
        })
 
 
def _update_particles(particles):
    for p in particles:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += 0.15          # gravity
        p["life"] -= 1
    particles[:] = [p for p in particles if p["life"] > 0]
 
 
def _draw_particles(surface, particles):
    for p in particles:
        alpha_ratio = p["life"] / p["max_life"]
        col = tuple(int(c * alpha_ratio) for c in p["colour"])
        size = max(1, int(p["size"] * alpha_ratio))
        pygame.draw.circle(surface, col, (int(p["x"]), int(p["y"])), size)
 
 
# ─────────────────────────────────────────────
#  Scrolling star background
# ─────────────────────────────────────────────
class StarField:
    def __init__(self, w, h, count=80):
        self.stars = [
            [random.randint(0, w), random.randint(0, h),
             random.uniform(0.3, 1.8), random.randint(120, 220)]
            for _ in range(count)
        ]
        self.w, self.h = w, h
 
    def update(self):
        for s in self.stars:
            s[1] += s[2]
            if s[1] > self.h:
                s[1] = 0
                s[0] = random.randint(0, self.w)
 
    def draw(self, surface):
        for x, y, speed, brightness in self.stars:
            r = 1 if speed < 1.0 else 2
            pygame.draw.circle(surface, (brightness, brightness, brightness), (int(x), int(y)), r)
 
 
# ─────────────────────────────────────────────
#  Fonts (loaded once)
# ─────────────────────────────────────────────
_fonts = {}
 
def _font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = pygame.font.SysFont("Segoe UI" if not bold else "Segoe UI", size, bold=bold)
    return _fonts[key]
 
 
# ─────────────────────────────────────────────
#  High-score persistence (simple text file)
# ─────────────────────────────────────────────
HISCORE_FILE = "hiscore.txt"
 
def _load_hiscore():
    try:
        with open(HISCORE_FILE, "r") as f:
            return int(f.read().strip())
    except Exception:
        return 0
 
def _save_hiscore(score):
    try:
        with open(HISCORE_FILE, "w") as f:
            f.write(str(score))
    except Exception:
        pass
 
 
# ═════════════════════════════════════════════
#  GameEngine
# ═════════════════════════════════════════════
class GameEngine:
 
    # ── gestures ──────────────────────────────
    def move_left(self):
        self.player.x -= self.player_speed
 
    def move_right(self):
        self.player.x += self.player_speed
 
    def toggle_pause(self):
        self.paused = not self.paused
 
    # ── init ──────────────────────────────────
    def __init__(self):
        pygame.init()
        self.width  = 800
        self.height = 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Gesture Dodge")
        self.clock = pygame.time.Clock()
 
        # Game state machine:  "start" | "playing" | "game_over"
        self.state = "start"
 
        # Player
        self.player       = pygame.Rect(350, 550, 100, 20)
        self.player_speed = 8
 
        # Falling objects
        self.objects     = []
        self.spawn_delay = 30
 
        self.score    = 0
        self.running  = True
        self.paused   = False
 
        self.last_gesture    = None
        self.gesture_cooldown = 15
        self.cooldown_counter = 0
 
        # Visual extras
        self.stars     = StarField(self.width, self.height)
        self.particles = []
 
        # High score
        self.hiscore = _load_hiscore()
 
        # For animated pulse on start screen
        self._tick = 0
 
        # Track if collision just happened (for particle burst)
        self._just_died = False
 
    # ── object spawning ───────────────────────
    def spawn_object(self):
        x = random.randint(0, self.width - 40)
        self.objects.append(pygame.Rect(x, 0, 40, 40))
 
    def _reset_game(self):
        self.player     = pygame.Rect(350, 550, 100, 20)
        self.objects    = []
        self.score      = 0
        self.paused     = False
        self._just_died = False
        self.particles  = []
        self.state      = "playing"
 
    # ── update (gameplay only) ─────────────────
    def update(self):
        for obj in self.objects:
            obj.y += 5
            if obj.colliderect(self.player):
                self._just_died = True
                self.state = "game_over"
                if self.score > self.hiscore:
                    self.hiscore = self.score
                    _save_hiscore(self.hiscore)
                return
 
        self.objects = [obj for obj in self.objects if obj.y < self.height]
        self.score  += 1
 
    # ══════════════════════════════════════════
    #  DRAW: Start Screen
    # ══════════════════════════════════════════
    def draw_start_screen(self):
        self._tick += 1
        self.screen.fill(BG_DARK)
        self.stars.draw(self.screen)
 
        W, H = self.width, self.height
 
        # ── title ────────────────────────────
        title_font = _font(72, bold=True)
        sub_font   = _font(22)
        label_font = _font(18)
        btn_font   = _font(20, bold=True)
 
        # Subtle rainbow title glow effect
        glow_col = (
            int(100 + 80 * math.sin(self._tick * 0.04)),
            int(180 + 60 * math.sin(self._tick * 0.04 + 2)),
            int(220 + 35 * math.sin(self._tick * 0.04 + 4)),
        )
        _text(self.screen, "GESTURE", title_font, glow_col,        W // 2, 115)
        _text(self.screen, "DODGE",   title_font, ACCENT_GREEN,    W // 2, 185)
 
        _text(self.screen, "Control the paddle with your hand gestures!", sub_font, GREY, W // 2, 240)
 
        # ── gesture guide cards ──────────────
        cards = [
            ("✋", "PALM",  "Move LEFT",  ACCENT_BLUE),
            ("✊", "FIST",  "Move RIGHT", ACCENT_CORAL),
            ("☝️", "POINT", "Pause",      ACCENT_YELLOW),
        ]
        card_w, card_h = 180, 130
        total_w = len(cards) * card_w + (len(cards) - 1) * 20
        start_x = (W - total_w) // 2
 
        for i, (emoji, gesture_name, action, col) in enumerate(cards):
            cx = start_x + i * (card_w + 20)
            card_rect = pygame.Rect(cx, 275, card_w, card_h)
 
            # Card background
            card_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
            pygame.draw.rect(card_surf, (*col, 30), (0, 0, card_w, card_h), border_radius=12)
            pygame.draw.rect(card_surf, (*col, 120), (0, 0, card_w, card_h), width=2, border_radius=12)
            self.screen.blit(card_surf, (cx, 275))
 
            # Emoji
            emoji_font = _font(36)
            _text(self.screen, emoji, emoji_font, WHITE, cx + card_w // 2, 310)
            # Gesture name
            _text(self.screen, gesture_name, _font(15, bold=True), col,   cx + card_w // 2, 355)
            # Action
            _text(self.screen, action,       label_font,           WHITE, cx + card_w // 2, 378)
 
        # ── start button ─────────────────────
        pulse = abs(math.sin(self._tick * 0.05))
        btn_col = (
            int(ACCENT_GREEN[0] * 0.6 + ACCENT_GREEN[0] * 0.4 * pulse),
            int(ACCENT_GREEN[1] * 0.6 + ACCENT_GREEN[1] * 0.4 * pulse),
            int(ACCENT_GREEN[2] * 0.6 + ACCENT_GREEN[2] * 0.4 * pulse),
        )
        btn_rect = pygame.Rect(W // 2 - 130, 435, 260, 52)
        _glow_rect(self.screen, ACCENT_GREEN, btn_rect, radius=14, alpha=int(60 * pulse))
        _pill_button(self.screen, "✊  RAISE FIST TO START", btn_font, btn_rect, btn_col, BG_DARK)
 
        # ── high score ───────────────────────
        if self.hiscore > 0:
            hs_txt = _font(18).render(f"🏆  Best: {self.hiscore}", True, ACCENT_YELLOW)
            self.screen.blit(hs_txt, hs_txt.get_rect(center=(W // 2, 510)))
 
        # ── keyboard hint ─────────────────────
        _text(self.screen, "or press  SPACE  to start with keyboard", _font(14), DIM, W // 2, 545)
 
        pygame.display.update()
 
    # ══════════════════════════════════════════
    #  DRAW: Playing Screen
    # ══════════════════════════════════════════
    def draw(self):
        self.screen.fill(BG_MID)
        self.stars.draw(self.screen)
 
        # ── falling objects ──
        for obj in self.objects:
            _glow_rect(self.screen, ACCENT_CORAL, obj, radius=6, alpha=50)
            pygame.draw.rect(self.screen, ACCENT_CORAL, obj, border_radius=6)
            # tiny shine
            shine = pygame.Rect(obj.x + 6, obj.y + 5, obj.w - 12, 5)
            pygame.draw.rect(self.screen, (255, 160, 150), shine, border_radius=3)
 
        # ── player ──
        _glow_rect(self.screen, ACCENT_GREEN, self.player, radius=10, alpha=70)
        pygame.draw.rect(self.screen, ACCENT_GREEN, self.player, border_radius=8)
        shine_p = pygame.Rect(self.player.x + 8, self.player.y + 4, self.player.w - 16, 5)
        pygame.draw.rect(self.screen, (150, 255, 210), shine_p, border_radius=3)
 
        # ── particles ──
        _draw_particles(self.screen, self.particles)
 
        # ── HUD ──
        score_font = _font(26, bold=True)
        score_surf = score_font.render(f"Score:  {self.score}", True, WHITE)
        self.screen.blit(score_surf, (20, 18))
 
        hs_surf = _font(18).render(f"Best: {self.hiscore}", True, ACCENT_YELLOW)
        self.screen.blit(hs_surf, (self.width - hs_surf.get_width() - 20, 22))
 
        # ── pause banner ──
        if self.paused:
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((10, 12, 24, 160))
            self.screen.blit(overlay, (0, 0))
            _text(self.screen, "PAUSED", _font(64, bold=True), ACCENT_YELLOW,
                  self.width // 2, self.height // 2 - 20)
            _text(self.screen, "✌  Point finger again to resume",
                  _font(20), GREY, self.width // 2, self.height // 2 + 50)
 
        pygame.display.update()
 
    # ══════════════════════════════════════════
    #  DRAW: Game Over Screen
    # ══════════════════════════════════════════
    def draw_game_over(self):
        self._tick += 1
        self.screen.fill(BG_DARK)
        self.stars.draw(self.screen)
 
        W, H = self.width, self.height
 
        # ── particle burst on death ──
        if self._just_died:
            _particle_burst(self.particles, self.player.centerx, self.player.centery,
                            ACCENT_CORAL, count=30)
            self._just_died = False
 
        _update_particles(self.particles)
        _draw_particles(self.screen, self.particles)
 
        # ── dark card ──
        card = pygame.Surface((480, 360), pygame.SRCALPHA)
        pygame.draw.rect(card, (20, 24, 44, 230), (0, 0, 480, 360), border_radius=22)
        pygame.draw.rect(card, (*ACCENT_CORAL, 180),  (0, 0, 480, 360), width=2, border_radius=22)
        self.screen.blit(card, (W // 2 - 240, H // 2 - 200))
 
        # ── GAME OVER title ──
        _text(self.screen, "GAME OVER", _font(58, bold=True), ACCENT_CORAL, W // 2, H // 2 - 150)
 
        # ── score readout ──
        _text(self.screen, "Your Score", _font(18),         GREY,         W // 2, H // 2 - 85)
        _text(self.screen, str(self.score), _font(72, bold=True), WHITE,  W // 2, H // 2 - 38)
 
        # ── new high score badge ──
        if self.score >= self.hiscore and self.score > 0:
            badge_rect = pygame.Rect(W // 2 - 110, H // 2 + 22, 220, 34)
            pygame.draw.rect(self.screen, ACCENT_YELLOW, badge_rect, border_radius=17)
            _text(self.screen, "🏆  NEW HIGH SCORE!", _font(16, bold=True), BG_DARK,
                  W // 2, H // 2 + 39)
        else:
            _text(self.screen, f"Best: {self.hiscore}", _font(18), ACCENT_YELLOW, W // 2, H // 2 + 36)
 
        # ── restart button ──
        pulse = abs(math.sin(self._tick * 0.06))
        btn_col = (
            int(ACCENT_GREEN[0] * (0.7 + 0.3 * pulse)),
            int(ACCENT_GREEN[1] * (0.7 + 0.3 * pulse)),
            int(ACCENT_GREEN[2] * (0.7 + 0.3 * pulse)),
        )
        btn_rect = pygame.Rect(W // 2 - 140, H // 2 + 80, 280, 52)
        _glow_rect(self.screen, ACCENT_GREEN, btn_rect, radius=14, alpha=int(60 * pulse))
        _pill_button(self.screen, "✊  RAISE FIST TO RESTART", _font(19, bold=True),
                     btn_rect, btn_col, BG_DARK)
 
        # ── quit hint ──
        _text(self.screen, "or press  Q  to quit", _font(14), DIM, W // 2, H // 2 + 158)
 
        pygame.display.update()
 
    # ══════════════════════════════════════════
    #  Main run loop
    # ══════════════════════════════════════════
    def run(self, gesture_engine):
        frame_count = 0
 
        while self.running:
            self.clock.tick(30)
 
            # ── common event handling ──────────
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
 
                if event.type == pygame.KEYDOWN:
                    # Keyboard fallbacks (useful for demo / no camera)
                    if self.state == "start":
                        if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                            self._reset_game()
                            frame_count = 0
 
                    elif self.state == "playing":
                        if event.key == pygame.K_LEFT:
                            self.move_left()
                        elif event.key == pygame.K_RIGHT:
                            self.move_right()
                        elif event.key == pygame.K_p:
                            self.toggle_pause()
 
                    elif self.state == "game_over":
                        if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                            self._reset_game()
                            frame_count = 0
                        elif event.key == pygame.K_q:
                            self.running = False
 
            # ── gesture input ──────────────────
            gesture = gesture_engine.detect_gesture()
 
            if self.state == "start":
                if gesture == "fist":
                    self._reset_game()
                    frame_count = 0
                self.stars.update()
                self.draw_start_screen()
 
            elif self.state == "playing":
                if gesture == "palm":
                    self.move_left()
                elif gesture == "fist":
                    self.move_right()
                elif gesture == "point":
                    self.toggle_pause()
 
                self.player.x = max(0, min(self.width - self.player.width, self.player.x))
 
                if not self.paused:
                    frame_count += 1
                    if frame_count % self.spawn_delay == 0:
                        self.spawn_object()
                    self.update()
 
                self.stars.update()
                self.draw()
 
            elif self.state == "game_over":
                if gesture == "fist":
                    self._reset_game()
                    frame_count = 0
                self.stars.update()
                self.draw_game_over()
 
        pygame.quit()
 