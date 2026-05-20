import pygame
import random
import sys
import json
import os

# Configuración básica
WIDTH, HEIGHT = 900, 600 # Un poco más ancho para el inventario
FPS = 60
SAVE_FILE = "save_game.json"

# Colores Premium
BG_COLOR = (15, 15, 25)
WHITE = (240, 240, 240)
DARK_GRAY = (40, 40, 50)
GOLD = (255, 215, 0)
HEALTH_RED = (220, 60, 60)
HEALTH_GREEN = (60, 190, 90)
BLUE_BTN = (50, 100, 180)
EXP_BLUE = (60, 130, 240)
INV_BG = (25, 25, 35)

class Enemy:
    def __init__(self, name, level, hp, color):
        self.name = name
        self.level = level
        self.max_hp = int(hp * (1 + (level - 1) * 0.2))
        self.hp = self.max_hp
        self.color = color
        self.attack_power = int(5 * (1 + (level - 1) * 0.15))
        self.exp_reward = 40 * level
        self.drops = ["Poción de Vida", "Espada Real", "Escudo Épico"]

    def take_damage(self, amount):
        self.hp -= amount
        return self.hp <= 0

    def get_drop(self):
        # 40% de probabilidad de drop
        if random.random() < 0.4:
            return random.choice(self.drops)
        return None

class Player:
    def __init__(self):
        self.hp = 100
        self.max_hp = 100
        self.level = 1
        self.exp = 0
        self.exp_to_next = 100
        self.attack_power = 15
        self.inventory = {} # Usamos dict para contar objetos {nombre: cantidad}
        self.load_game()

    def gain_exp(self, amount):
        self.exp += amount
        level_ups = 0
        while self.exp >= self.exp_to_next:
            self.level_up()
            level_ups += 1
        return level_ups

    def level_up(self):
        self.level += 1
        self.exp -= self.exp_to_next
        self.exp_to_next = int(self.exp_to_next * 1.3)
        self.max_hp += 25
        self.hp = self.max_hp
        self.attack_power += 8
        self.save_game()

    def save_game(self):
        data = {
            "level": self.level,
            "exp": self.exp,
            "exp_to_next": self.exp_to_next,
            "max_hp": self.max_hp,
            "attack_power": self.attack_power,
            "inventory": self.inventory
        }
        try:
            with open(SAVE_FILE, "w") as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Error guardando partida: {e}")

    def load_game(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r") as f:
                    data = json.load(f)
                    self.level = data.get("level", 1)
                    self.exp = data.get("exp", 0)
                    self.exp_to_next = data.get("exp_to_next", 100)
                    self.max_hp = data.get("max_hp", 100)
                    self.hp = self.max_hp
                    self.attack_power = data.get("attack_power", 15)
                    self.inventory = data.get("inventory", {})
            except Exception as e:
                print(f"Error cargando partida: {e}")

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("RPG con Inventario - Progreso Guardado")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Verdana", 22, bold=True)
        self.small_font = pygame.font.SysFont("Verdana", 16)
        self.player = Player()
        self.current_enemy = None
        self.messages = ["¡Bienvenido de nuevo!"]
        self.state = "BATTLE"
        self.spawn_enemy()

    def spawn_enemy(self):
        types = [
            ("Limo Verde", (80, 200, 80)),
            ("Esqueleto Guerrero", (210, 210, 210)),
            ("Dragón Infernal", (210, 40, 40))
        ]
        name, color = random.choice(types)
        lvl = random.randint(max(1, self.player.level - 1), self.player.level + 2)
        hp = 40 if "Limo" in name else (80 if "Esqueleto" in name else 150)
        self.current_enemy = Enemy(name, lvl, hp, color)
        self.state = "BATTLE"

    def add_message(self, text):
        self.messages.append(text)
        if len(self.messages) > 6:
            self.messages.pop(0)

    def player_attack(self):
        dmg = self.player.attack_power + random.randint(-4, 6)
        self.add_message(f"Atacas al {self.current_enemy.name} por {dmg} dmg.")
        if self.current_enemy.take_damage(dmg):
            self.enemy_defeated()
        else:
            self.enemy_attack()

    def enemy_attack(self):
        dmg = max(1, self.current_enemy.attack_power + random.randint(-2, 3))
        self.player.hp -= dmg
        self.add_message(f"El {self.current_enemy.name} te causa {dmg} dmg.")
        if self.player.hp <= 0:
            self.player.hp = 0
            self.state = "DEAD"

    def enemy_defeated(self):
        self.state = "WON"
        exp = self.current_enemy.exp_reward
        self.add_message(f"¡Derrotaste al {self.current_enemy.name}!")
        if self.player.gain_exp(exp) > 0:
            self.add_message(f"¡SUBISTE AL NIVEL {self.player.level}!")
            self.add_message(f"Vida y Daño aumentados.")
        
        drop = self.current_enemy.get_drop()
        if drop:
            self.player.inventory[drop] = self.player.inventory.get(drop, 0) + 1
            self.add_message(f"Encontraste: {drop}")
        
        self.player.save_game()

    def draw_bar(self, x, y, w, h, val, max_val, color):
        pygame.draw.rect(self.screen, (40, 40, 45), (x, y, w, h), border_radius=4)
        if max_val > 0:
            fill_w = int((val / max_val) * w)
            if fill_w > 0:
                pygame.draw.rect(self.screen, color, (x, y, fill_w, h), border_radius=4)

    def draw(self):
        self.screen.fill(BG_COLOR)
        
        # --- LADO IZQUIERDO: JUEGO (650px) ---
        pygame.draw.rect(self.screen, (30, 30, 45), (20, 20, 280, 130), border_radius=10)
        p_name = self.font.render(f"Guerrero Lvl {self.player.level}", True, WHITE)
        self.screen.blit(p_name, (35, 35))
        
        hp_txt = self.small_font.render(f"HP: {self.player.hp}/{self.player.max_hp}", True, WHITE)
        self.screen.blit(hp_txt, (35, 65))
        self.draw_bar(35, 85, 250, 15, self.player.hp, self.player.max_hp, HEALTH_GREEN)
        
        exp_txt = self.small_font.render(f"EXP: {self.player.exp}/{self.player.exp_to_next}", True, WHITE)
        self.screen.blit(exp_txt, (35, 110))
        self.draw_bar(35, 130, 250, 8, self.player.exp, self.player.exp_to_next, EXP_BLUE)
        
        dmg_txt = self.small_font.render(f"Daño Base: {self.player.attack_power}", True, GOLD)
        self.screen.blit(dmg_txt, (35, 145))

        if self.current_enemy:
            e_x, e_y = 320, HEIGHT//2 - 120
            pygame.draw.circle(self.screen, self.current_enemy.color, (e_x + 60, e_y + 60), 60)
            pygame.draw.circle(self.screen, (0,0,0), (e_x + 40, e_y + 50), 6)
            pygame.draw.circle(self.screen, (0,0,0), (e_x + 80, e_y + 50), 6)
            
            e_lbl = self.font.render(f"{self.current_enemy.name}", True, WHITE)
            self.screen.blit(e_lbl, (e_x + 60 - e_lbl.get_width()//2, e_y + 130))
            lvl_lbl = self.small_font.render(f"Nivel {self.current_enemy.level}", True, WHITE)
            self.screen.blit(lvl_lbl, (e_x + 60 - lvl_lbl.get_width()//2, e_y + 155))
            self.draw_bar(e_x - 15, e_y + 185, 150, 12, self.current_enemy.hp, self.current_enemy.max_hp, HEALTH_RED)

        pygame.draw.rect(self.screen, (20, 20, 30), (20, 420, 610, 110), border_radius=10)
        for i, msg in enumerate(self.messages):
            txt_color = GOLD if "¡" in msg else WHITE
            msg_img = self.small_font.render(msg, True, txt_color)
            self.screen.blit(msg_img, (40, 430 + i * 18))

        # --- LADO DERECHO: INVENTARIO (250px) ---
        pygame.draw.rect(self.screen, INV_BG, (650, 0, 250, 600))
        pygame.draw.line(self.screen, DARK_GRAY, (650, 0), (650, 600), 2)
        inv_title = self.font.render("MOCHILA", True, GOLD)
        self.screen.blit(inv_title, (725 - inv_title.get_width()//2, 20))
        
        y_off = 70
        if not self.player.inventory:
            empty_txt = self.small_font.render("(Vacío)", True, (100, 100, 110))
            self.screen.blit(empty_txt, (725 - empty_txt.get_width()//2, y_off))
        else:
            for item, count in self.player.inventory.items():
                item_txt = self.small_font.render(f"{item} x{count}", True, WHITE)
                self.screen.blit(item_txt, (670, y_off))
                y_off += 30

        btn_rect = pygame.Rect(225, 540, 200, 50)
        btn_col = BLUE_BTN if self.state == "BATTLE" else (HEALTH_GREEN if self.state == "WON" else HEALTH_RED)
        pygame.draw.rect(self.screen, btn_col, btn_rect, border_radius=12)
        label = "ATACAR" if self.state == "BATTLE" else ("CONTINUAR" if self.state == "WON" else "REINTENTAR")
        btn_txt = self.font.render(label, True, WHITE)
        self.screen.blit(btn_txt, (btn_rect.centerx - btn_txt.get_width()//2, btn_rect.centery - btn_txt.get_height()//2))

        pygame.display.flip()

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    x, y = event.pos
                    if 225 <= x <= 425 and 540 <= y <= 590:
                        if self.state == "BATTLE":
                            self.player_attack()
                        elif self.state == "WON":
                            self.spawn_enemy()
                        elif self.state == "DEAD":
                            if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)
                            self.player = Player()
                            self.spawn_enemy()
            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    Game().run()
