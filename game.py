import random
import sys
from dataclasses import dataclass

import pygame

# --- Config ---
TILE_SIZE = 32
MAP_WIDTH = 20
MAP_HEIGHT = 15
SCREEN_WIDTH = TILE_SIZE * MAP_WIDTH
SCREEN_HEIGHT = TILE_SIZE * MAP_HEIGHT + 120
FPS = 60

# Colors
BLACK = (20, 20, 20)
WHITE = (245, 245, 245)
GREEN = (86, 168, 68)
DARK_GREEN = (56, 118, 44)
BROWN = (120, 90, 70)
BLUE = (70, 100, 180)
RED = (185, 70, 70)
YELLOW = (224, 201, 66)
GRAY = (180, 180, 180)


@dataclass
class Creature:
    name: str
    level: int
    max_hp: int
    attack: int

    def __post_init__(self):
        self.hp = self.max_hp

    def damage(self) -> int:
        base = random.randint(max(1, self.attack - 3), self.attack + 3)
        return max(1, base)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Pocket Quest (Pokémon Red-inspired)")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 20)
        self.small_font = pygame.font.SysFont("consolas", 16)

        self.player_x = 2
        self.player_y = 2
        self.steps = 0

        # 0 = path, 1 = tall grass, 2 = wall
        self.map_data = self._generate_map()

        self.state = "overworld"  # overworld, battle, game_over, win
        self.player_mon = Creature("Pyron", 5, 35, 9)
        self.enemy_mon = None

        self.message = "Use arrow keys to move. Walk in tall grass to find wild creatures."
        self.battle_options = ["Fight", "Heal", "Run"]
        self.selected_option = 0
        self.potions = 3

    def _generate_map(self):
        data = [[0 for _ in range(MAP_WIDTH)] for _ in range(MAP_HEIGHT)]

        # border walls
        for y in range(MAP_HEIGHT):
            for x in range(MAP_WIDTH):
                if x == 0 or y == 0 or x == MAP_WIDTH - 1 or y == MAP_HEIGHT - 1:
                    data[y][x] = 2

        # grass patches
        for y in range(3, 11):
            for x in range(5, 10):
                data[y][x] = 1
        for y in range(6, 13):
            for x in range(12, 17):
                data[y][x] = 1

        # a few inner walls
        walls = [(8, 2), (8, 3), (8, 4), (13, 4), (14, 4), (4, 10), (4, 11)]
        for x, y in walls:
            data[y][x] = 2

        return data

    def spawn_enemy(self):
        candidates = [
            Creature("Leafling", random.randint(3, 5), random.randint(22, 30), random.randint(6, 8)),
            Creature("Bubbit", random.randint(4, 6), random.randint(25, 34), random.randint(7, 9)),
            Creature("Sparkit", random.randint(5, 7), random.randint(28, 36), random.randint(8, 10)),
        ]
        self.enemy_mon = random.choice(candidates)

    def move_player(self, dx, dy):
        nx = self.player_x + dx
        ny = self.player_y + dy

        if self.map_data[ny][nx] == 2:
            self.message = "A wall blocks your way."
            return

        self.player_x = nx
        self.player_y = ny
        self.steps += 1

        if self.map_data[ny][nx] == 1 and random.random() < 0.15:
            self.spawn_enemy()
            self.state = "battle"
            self.selected_option = 0
            self.message = f"A wild {self.enemy_mon.name} appeared!"
        else:
            self.message = f"Step {self.steps}. Explore the grass to battle."

    def do_enemy_turn(self):
        dmg = self.enemy_mon.damage()
        self.player_mon.hp = max(0, self.player_mon.hp - dmg)
        self.message = f"{self.enemy_mon.name} hits for {dmg} damage!"
        if self.player_mon.hp <= 0:
            self.state = "game_over"
            self.message = "Your creature fainted! Game over. Press R to restart."

    def player_action(self):
        if self.selected_option == 0:  # Fight
            dmg = self.player_mon.damage()
            self.enemy_mon.hp = max(0, self.enemy_mon.hp - dmg)
            self.message = f"{self.player_mon.name} attacks for {dmg}!"

            if self.enemy_mon.hp <= 0:
                self.message = f"You defeated {self.enemy_mon.name}! Keep exploring."
                self.state = "overworld"
                if self.steps >= 80:
                    self.state = "win"
                    self.message = "You trained enough and became champion! Press R to replay."
                return

            self.do_enemy_turn()

        elif self.selected_option == 1:  # Heal
            if self.potions <= 0:
                self.message = "No potions left!"
                return
            heal = random.randint(10, 16)
            self.player_mon.hp = min(self.player_mon.max_hp, self.player_mon.hp + heal)
            self.potions -= 1
            self.message = f"Used potion. Restored {heal} HP."
            self.do_enemy_turn()

        elif self.selected_option == 2:  # Run
            if random.random() < 0.6:
                self.state = "overworld"
                self.message = "You escaped safely."
            else:
                self.message = "Couldn't escape!"
                self.do_enemy_turn()

    def reset(self):
        self.player_x = 2
        self.player_y = 2
        self.steps = 0
        self.state = "overworld"
        self.player_mon = Creature("Pyron", 5, 35, 9)
        self.enemy_mon = None
        self.message = "New game started."
        self.potions = 3

    def draw_map(self):
        for y in range(MAP_HEIGHT):
            for x in range(MAP_WIDTH):
                tile = self.map_data[y][x]
                rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

                if tile == 0:
                    pygame.draw.rect(self.screen, BROWN, rect)
                elif tile == 1:
                    pygame.draw.rect(self.screen, GREEN, rect)
                    pygame.draw.rect(self.screen, DARK_GREEN, rect, 2)
                else:
                    pygame.draw.rect(self.screen, BLUE, rect)

        # player
        prect = pygame.Rect(
            self.player_x * TILE_SIZE + 6,
            self.player_y * TILE_SIZE + 6,
            TILE_SIZE - 12,
            TILE_SIZE - 12,
        )
        pygame.draw.rect(self.screen, RED, prect)

    def draw_hud(self):
        hud_y = TILE_SIZE * MAP_HEIGHT
        hud_rect = pygame.Rect(0, hud_y, SCREEN_WIDTH, 120)
        pygame.draw.rect(self.screen, BLACK, hud_rect)
        pygame.draw.rect(self.screen, WHITE, hud_rect, 2)

        lines = [
            f"{self.player_mon.name} HP: {self.player_mon.hp}/{self.player_mon.max_hp}  Potions: {self.potions}",
            self.message,
        ]

        if self.state == "battle" and self.enemy_mon:
            lines.insert(1, f"Wild {self.enemy_mon.name} HP: {self.enemy_mon.hp}/{self.enemy_mon.max_hp}")
            options = "   ".join(
                [f"[{o}]" if i == self.selected_option else o for i, o in enumerate(self.battle_options)]
            )
            lines.append(f"Choose action: {options} (Left/Right + Enter)")
        elif self.state == "overworld":
            lines.append("Move: Arrow keys | Quit: ESC")
        elif self.state in {"game_over", "win"}:
            lines.append("Press R to restart or ESC to quit.")

        for i, text in enumerate(lines):
            surf = self.small_font.render(text, True, WHITE)
            self.screen.blit(surf, (12, hud_y + 10 + i * 24))

    def run(self):
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False

                    if self.state == "overworld":
                        if event.key == pygame.K_UP:
                            self.move_player(0, -1)
                        elif event.key == pygame.K_DOWN:
                            self.move_player(0, 1)
                        elif event.key == pygame.K_LEFT:
                            self.move_player(-1, 0)
                        elif event.key == pygame.K_RIGHT:
                            self.move_player(1, 0)

                    elif self.state == "battle":
                        if event.key == pygame.K_LEFT:
                            self.selected_option = (self.selected_option - 1) % len(self.battle_options)
                        elif event.key == pygame.K_RIGHT:
                            self.selected_option = (self.selected_option + 1) % len(self.battle_options)
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self.player_action()

                    elif self.state in {"game_over", "win"} and event.key == pygame.K_r:
                        self.reset()

            self.screen.fill(BLACK)
            self.draw_map()
            self.draw_hud()
            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
