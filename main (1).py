import pygame
import os
import random
pygame.font.init()

# --- WINDOW SETTINGS ---
WIDTH, HEIGHT = 1280, 670
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Galactic Shooter")

# --- PATH MANAGEMENT ---
SCRIPT_DIR = os.path.dirname(__file__)
def get_asset_path(filename):
    return os.path.join(SCRIPT_DIR, "assets", filename)

# --- LOAD ASSETS ---
RED_SPACE_SHIP = pygame.image.load(get_asset_path("pixel_ship_red_small.png"))
GREEN_SPACE_SHIP = pygame.image.load(get_asset_path("pixel_ship_green_small.png"))
BLUE_SPACE_SHIP = pygame.image.load(get_asset_path("pixel_ship_blue_small.png"))
YELLOW_SPACE_SHIP = pygame.image.load(get_asset_path("pixel_ship_yellow.png"))

RED_LASER = pygame.image.load(get_asset_path("pixel_laser_red.png"))
GREEN_LASER = pygame.image.load(get_asset_path("pixel_laser_green.png"))
BLUE_LASER = pygame.image.load(get_asset_path("pixel_laser_blue.png"))
YELLOW_LASER = pygame.image.load(get_asset_path("pixel_laser_yellow.png"))

coin_img = pygame.image.load(get_asset_path("coin.png"))
coin_img = pygame.transform.scale(coin_img, (30, 30))

asteroid_img = pygame.image.load(get_asset_path("asteroid.png"))
asteroid_img = pygame.transform.scale(asteroid_img, (60, 60))
checkpoint_img = pygame.image.load(get_asset_path("checkpoint.png"))
checkpoint_img = pygame.transform.scale(checkpoint_img, (48, 48))

BG = pygame.transform.scale(pygame.image.load(get_asset_path("background-black.png")), (WIDTH, HEIGHT))

# --- HIGH SCORE HANDLING ---
HIGH_SCORE_FILE = os.path.join(SCRIPT_DIR, "highscore.txt")
def load_high_score():
    try:
        with open(HIGH_SCORE_FILE, 'r') as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError):
        return 0
def save_high_score(score):
    try:
        current = load_high_score()
        if score > current:
            with open(HIGH_SCORE_FILE, 'w') as f:
                f.write(str(score))
    except Exception as e:
        print("Error saving high score:", e)

# --- Upgrade constants (tweak here) ---
COOLDOWN_DECREASE = 4      # each checkpoint reduces cooldown by this much
MIN_COOLDOWN = 6          # minimum cooldown allowed
HEALTH_INCREASE = 20      # max health increase per checkpoint
SPEED_INCREASE = 1        # movement speed increase per checkpoint
MAX_SPEED_CAP = 12        # maximum player speed

# --- Upgrade Costs ---
UPGRADE_COSTS = {
    "faster_shooting": 200,
    "more_health": 300,
    "faster_movement": 250
}

# --- Enemy Coin Rewards ---
ENEMY_REWARDS = {
    "blue": 100,
    "green": 150,
    "red": 200
}

# --- CLASSES ---
class Laser:
    def __init__(self, x, y, img):
        self.x = x
        self.y = y
        self.img = img
        self.mask = pygame.mask.from_surface(self.img)
    def draw(self, window):
        window.blit(self.img, (self.x, self.y))
    def move(self, vel):
        self.y += vel
    def off_screen(self, height):
        return not (0 <= self.y <= height)
    def collision(self, obj):
        return collide(self, obj)

class Ship:
    COOLDOWN = 30
    def __init__(self, x, y, health=100):
        self.x = x
        self.y = y
        self.health = health
        self.ship_img = None
        self.laser_img = None
        self.lasers = []
        self.cool_down_counter = 0
    def draw(self, window):
        window.blit(self.ship_img, (self.x, self.y))
        for laser in self.lasers:
            laser.draw(window)
    def move_lasers(self, vel, obj):
        self.cooldown()
        for laser in self.lasers[:]:
            laser.move(vel)
            if laser.off_screen(HEIGHT):
                self.lasers.remove(laser)
            elif laser.collision(obj):
                obj.health -= 10
                self.lasers.remove(laser)
    def cooldown(self):
        if self.cool_down_counter >= self.COOLDOWN:
            self.cool_down_counter = 0
        elif self.cool_down_counter > 0:
            self.cool_down_counter += 1
    def shoot(self):
        if self.cool_down_counter == 0:
            laser_x = self.x + self.get_width()//2 - self.laser_img.get_width()//2
            laser = Laser(laser_x, self.y, self.laser_img)
            self.lasers.append(laser)
            self.cool_down_counter = 1
    def get_width(self):
        return self.ship_img.get_width()
    def get_height(self):
        return self.ship_img.get_height()

class Player(Ship):
    def __init__(self, x, y, health=100, speed=5):
        super().__init__(x, y, health)
        self.ship_img = YELLOW_SPACE_SHIP
        self.laser_img = YELLOW_LASER
        self.mask = pygame.mask.from_surface(self.ship_img)
        self.max_health = health
        self.speed = speed
    def move_lasers(self, vel, objs):
        self.cooldown()
        hits = []
        for laser in self.lasers[:]:
            laser.move(vel)
            if laser.off_screen(HEIGHT):
                self.lasers.remove(laser)
            else:
                for obj in objs:
                    if laser.collision(obj):
                        hits.append((obj, laser))
        return hits
    def draw(self, window):
        super().draw(window)
        self.healthbar(window)
    def healthbar(self, window):
        pygame.draw.rect(window, (255, 0, 0),
                        (self.x, self.y + self.ship_img.get_height() + 10, self.ship_img.get_width(), 10))
        pygame.draw.rect(window, (0, 255, 0),
                        (self.x, self.y + self.ship_img.get_height() + 10,
                          self.ship_img.get_width() * (self.health / self.max_health), 10))

class Enemy(Ship):
    COLOR_MAP = {
        "red": (RED_SPACE_SHIP, RED_LASER),
        "green": (GREEN_SPACE_SHIP, GREEN_LASER),
        "blue": (BLUE_SPACE_SHIP, BLUE_LASER)
    }
    def __init__(self, x, y, color, health=100):
        super().__init__(x, y, health)
        self.ship_img, self.laser_img = self.COLOR_MAP[color]
        self.mask = pygame.mask.from_surface(self.ship_img)
        self.color = color
    def move(self, vel):
        self.y += vel
    def move_lasers(self, vel, player):
        self.cooldown()
        for laser in self.lasers[:]:
            laser.move(vel)
            if laser.off_screen(HEIGHT):
                self.lasers.remove(laser)
            elif laser.collision(player):
                player.health -= 10
                self.lasers.remove(laser)

class Coin:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.img = coin_img
        self.mask = pygame.mask.from_surface(self.img)
    def draw(self, window):
        window.blit(self.img, (self.x, self.y))
    def move(self, vel):
        self.y += vel
    def off_screen(self, height):
        return self.y > height

class Asteroid:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.img = asteroid_img
        self.mask = pygame.mask.from_surface(self.img)
    def draw(self, window):
        window.blit(self.img, (self.x, self.y))
    def move(self, vel):
        self.y += vel
    def off_screen(self, height):
        return self.y > height

class Checkpoint:
    """Collectible that upgrades the player when collected."""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.img = checkpoint_img
        self.mask = pygame.mask.from_surface(self.img)
    def draw(self, window):
        window.blit(self.img, (self.x, self.y))
    def move(self, vel):
        self.y += vel
    def off_screen(self, height):
        return self.y > height

# --- COLLISION ---
def collide(obj1, obj2):
    offset_x = obj2.x - obj1.x
    offset_y = obj2.y - obj1.y
    overlap = obj1.mask.overlap(obj2.mask, (offset_x, offset_y))
    return overlap is not None

# --- MAIN GAME LOOP ---
def main():
    run = True
    FPS = 60
    level = 0
    lives = 5
    score = 0
    coins_collected = 0
    high_score = load_high_score()
    player = Player(300, 600, health=100, speed=5)

    main_font = pygame.font.SysFont("comicsans", 50)
    lost_font = pygame.font.SysFont("comicsans", 60)
    score_font = pygame.font.SysFont("comicsans", 40)

    enemies = []
    coins = []
    asteroids = []
    checkpoints = []

    wave_length = 5
    enemy_vel = 1
    coin_vel = 2
    asteroid_vel = 2
    checkpoint_vel = 1.5
    laser_vel = 5

    clock = pygame.time.Clock()
    lost = False
    lost_count = 0
    bg_y_pos = 0
    bg_vel = 1

    checkpoint_spawned_for_level = False  # Track checkpoint per 2-level interval

    def redraw_window():
        nonlocal bg_y_pos
        bg_y_pos += bg_vel
        if bg_y_pos > HEIGHT:
            bg_y_pos = 0
        WIN.blit(BG, (0, bg_y_pos))
        WIN.blit(BG, (0, bg_y_pos - HEIGHT))

        lives_label = main_font.render(f"Lives: {lives}", 1, (255, 255, 255))
        level_label = main_font.render(f"Level: {level}", 1, (255, 255, 255))
        score_label = score_font.render(f"Score: {score}", 1, (255, 255, 0))
        high_score_label = score_font.render(f"High Score: {high_score}", 1, (0, 255, 255))
        coin_label = score_font.render(f"Coins: {coins_collected}", 1, (255, 215, 0))

        WIN.blit(lives_label, (10, 10))
        WIN.blit(level_label, (WIDTH - level_label.get_width() - 10, 10))
        WIN.blit(score_label, (10, 60))
        WIN.blit(coin_label, (10, 100))
        WIN.blit(high_score_label, (WIDTH - high_score_label.get_width() - 10, 60))

        for enemy in enemies:
            enemy.draw(WIN)
        for coin in coins:
            coin.draw(WIN)
        for asteroid in asteroids:
            asteroid.draw(WIN)
        for cp in checkpoints:
            cp.draw(WIN)

        player.draw(WIN)

        if lost:
            lost_label = lost_font.render("YOU LOST!", 1, (255, 255, 255))
            WIN.blit(lost_label, (WIDTH / 2 - lost_label.get_width() / 2, HEIGHT / 2))

        pygame.display.update()

    def upgrade_menu():
        """Pause game and let player choose upgrade using coins."""
        nonlocal coins_collected
        upgrade_font = pygame.font.SysFont("comicsans", 40)
        run_menu = True
        while run_menu:
            WIN.blit(BG, (0, 0))
            title = upgrade_font.render("Checkpoint! Choose an Upgrade:", 1, (255, 255, 255))
            balance = upgrade_font.render(f"Your Coins: {coins_collected}", 1, (255, 215, 0))
            option1 = upgrade_font.render(f"1) Faster Shooting - {UPGRADE_COSTS['faster_shooting']} coins", 1, (0, 255, 0))
            option2 = upgrade_font.render(f"2) More Health - {UPGRADE_COSTS['more_health']} coins", 1, (0, 255, 0))
            option3 = upgrade_font.render(f"3) Faster Movement - {UPGRADE_COSTS['faster_movement']} coins", 1, (0, 255, 0))
            WIN.blit(title, (WIDTH/2 - title.get_width()/2, 200))
            WIN.blit(balance, (WIDTH/2 - balance.get_width()/2, 250))
            WIN.blit(option1, (WIDTH/2 - option1.get_width()/2, 320))
            WIN.blit(option2, (WIDTH/2 - option2.get_width()/2, 370))
            WIN.blit(option3, (WIDTH/2 - option3.get_width()/2, 420))

            # small hint
            hint = pygame.font.SysFont("comicsans", 24).render("Press 1 / 2 / 3 to buy (or ESC to skip)", 1, (200, 200, 200))
            WIN.blit(hint, (WIDTH/2 - hint.get_width()/2, 480))

            pygame.display.update()
            # Exit if out of coins
            if coins_collected < min(UPGRADE_COSTS.values()):
                no_coins_msg = upgrade_font.render("Not enough coins for more upgrades!", 1, (255, 100, 100))
                WIN.blit(no_coins_msg, (WIDTH / 2 - no_coins_msg.get_width() / 2, 540))
                pygame.display.update()
                pygame.time.delay(1200)
                run_menu = False
                continue
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    quit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        run_menu = False
                    elif event.key == pygame.K_1 and coins_collected >= UPGRADE_COSTS["faster_shooting"]:
                        # Reduce cooldown - use player's class attribute if present
                        if hasattr(player, "COOLDOWN"):
                            old_cd = getattr(player, "COOLDOWN", Ship.COOLDOWN)
                            new_cd = max(MIN_COOLDOWN, old_cd - COOLDOWN_DECREASE)
                            setattr(player, "COOLDOWN", new_cd)
                        else:
                            Ship.COOLDOWN = max(MIN_COOLDOWN, Ship.COOLDOWN - COOLDOWN_DECREASE)
                        coins_collected -= UPGRADE_COSTS["faster_shooting"]
                        
                    elif event.key == pygame.K_2 and coins_collected >= UPGRADE_COSTS["more_health"]:
                        player.max_health += HEALTH_INCREASE
                        player.health = player.max_health
                        coins_collected -= UPGRADE_COSTS["more_health"]
                        
                    elif event.key == pygame.K_3 and coins_collected >= UPGRADE_COSTS["faster_movement"]:
                        player.speed = min(MAX_SPEED_CAP, player.speed + SPEED_INCREASE)
                        coins_collected -= UPGRADE_COSTS["faster_movement"]
                        

    while run:
        clock.tick(FPS)
        redraw_window()

        if lives <= 0 or player.health <= 0:
            lost = True
            save_high_score(score)
            lost_count += 1

        if lost:
            if lost_count > FPS * 3:
                return
            else:
                continue

        # Spawn enemies and asteroids per wave
        if len(enemies) == 0:
            level += 1
            wave_length += 5
            enemy_vel += 0.3
            bg_vel = 1 + (level * 0.5)

            # Enemies: each gets tougher by +5 health per level
            for i in range(wave_length):
                color = random.choice(["red", "blue", "green"])
                enemy_health = 100 + (level * 5)  # +5 per level as requested
                enemy = Enemy(random.randrange(50, WIDTH - 100),
                            random.randrange(-1500, -100),
                            color,
                            health=enemy_health)
                enemies.append(enemy)

            # Asteroids (3 per wave)
            for i in range(3):
                ax = random.randrange(20, WIDTH - 80)
                ay = random.randrange(-1200, -100)
                asteroids.append(Asteroid(ax, ay))

        # Checkpoint once every 2 levels
        if level > 0 and level % 2 == 0 and not checkpoint_spawned_for_level:
            cx = random.randrange(40, WIDTH - 80)
            cy = -40
            checkpoints.append(Checkpoint(cx, cy))
            checkpoint_spawned_for_level = True
        elif level % 2 != 0:
            checkpoint_spawned_for_level = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                quit()

        # Player movement
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] and player.x - player.speed > 0:
            player.x -= player.speed
        if keys[pygame.K_d] and player.x + player.speed + player.get_width() < WIDTH:
            player.x += player.speed
        if keys[pygame.K_w] and player.y - player.speed > 0:
            player.y -= player.speed
        if keys[pygame.K_s] and player.y + player.speed + player.get_height() + 15 < HEIGHT:
            player.y += player.speed
        if keys[pygame.K_SPACE]:
            player.shoot()

        # Enemy logic
        for enemy in enemies[:]:
            enemy.move(enemy_vel)
            enemy.move_lasers(laser_vel, player)
            if random.randrange(0, 2 * 60) == 1:
                enemy.shoot()

            if collide(enemy, player):
                player.health -= 10
                enemies.remove(enemy)
            elif enemy.y + enemy.get_height() > HEIGHT:
                lives -= 1
                enemies.remove(enemy)

        # Player lasers hitting enemies
        hits = player.move_lasers(-laser_vel, enemies)
        for obj, laser in hits:
            if obj in enemies:
                reward = ENEMY_REWARDS.get(obj.color, 100)
                enemies.remove(obj)
                score += reward
                coins_collected += reward
                if laser in player.lasers:
                    player.lasers.remove(laser)
                coins.append(Coin(obj.x, obj.y))

        # Asteroids
        for asteroid in asteroids[:]:
            asteroid.move(asteroid_vel)
            if collide(asteroid, player):
                player.health -= 20
                asteroids.remove(asteroid)
            elif asteroid.off_screen(HEIGHT):
                asteroids.remove(asteroid)

        # Coins (spawned from enemies)
        for coin in coins[:]:
            coin.move(coin_vel)
            if collide(coin, player):
                # pickup coin on contact
                coins_collected += 10
                coins.remove(coin)
            elif coin.off_screen(HEIGHT):
                coins.remove(coin)

        # Checkpoints (upgrade)
        for cp in checkpoints[:]:
            cp.move(checkpoint_vel)
            if collide(cp, player):
                upgrade_menu()
                checkpoints.remove(cp)
            elif cp.off_screen(HEIGHT):
                checkpoints.remove(cp)

def main_menu():
    title_font = pygame.font.SysFont("comicsans", 70)
    subtitle_font = pygame.font.SysFont("comicsans", 50)
    run = True
    while run:
        WIN.blit(BG, (0, 0))
        title_label = title_font.render("GALACTIC SHOOTER", 1, (255, 255, 255))
        start_label = subtitle_font.render("Click to Play", 1, (0, 255, 0))
        high_score_label = subtitle_font.render(f"Highest Score: {load_high_score()}", 1, (255, 255, 0))
        instructions = pygame.font.SysFont("comicsans", 28).render("WASD to move, SPACE to shoot", 1, (200, 200, 200))

        WIN.blit(title_label, (WIDTH / 2 - title_label.get_width() / 2, 200))
        WIN.blit(high_score_label, (WIDTH / 2 - high_score_label.get_width() / 2, 300))
        WIN.blit(start_label, (WIDTH / 2 - start_label.get_width() / 2, 380))
        WIN.blit(instructions, (WIDTH / 2 - instructions.get_width() / 2, 450))

        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                main()
    pygame.quit()

if __name__ == "__main__":
    main_menu()
