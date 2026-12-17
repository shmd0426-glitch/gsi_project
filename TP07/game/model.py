"""MODÈLE : toute la logique du jeu (aucun dessin, aucun clavier).

Jeu de plateforme à défilement horizontal (style Mario) :
le monde est long, le joueur avance, recule, saute et tire.
"""
import inspect
import math
import random
import sys
from abc import ABC, abstractmethod
from pathlib import Path

import pygame

import reflection

WIDTH, HEIGHT = 800, 600          # taille de l'écran
GROUND_Y = HEIGHT - 90            # hauteur du sol
ACTIVE_RANGE = 620                # un monstre ne bouge que s'il est proche
MAX_MONSTERS = 40                 # limite de monstres vivants en même temps
GRAVITY, JUMP_SPEED, MAX_FALL = 0.55, -13.5, 14
FPS = 60                          # images par seconde (durées en images)
ABILITY_FRAMES = 60 * FPS         # TP6 : un pouvoir temporaire dure 1 minute
COPY_FRAMES = 60 * FPS            # TP6 : les copies du joueur restent 1 minute
INVINCIBLE_FRAMES = 10 * FPS      # TP6 : l'invincibilité ne dure que 10 secondes
DAMAGE_FACTOR = 1.5               # difficulté : tous les dégâts reçus sont multipliés

# TP7 : le registre retrouve n'importe quelle classe de ce fichier à partir de son nom
REGISTRY = reflection.Registry(sys.modules[__name__])
LEVEL_DIR = Path(__file__).parent / "levels"      # TP7 : un fichier .json par niveau

NOIR, BLANC = (0, 0, 0), (255, 255, 255)
ROUGE, ORANGE, VIOLET = (230, 50, 50), (255, 150, 0), (170, 90, 220)
VERT, JAUNE, CYAN = (40, 200, 90), (255, 220, 0), (60, 220, 255)
GRIS, BLEU_CLAIR, ROSE = (140, 140, 150), (120, 180, 255), (255, 105, 180)


# ============================================================
#  Armes et projectiles
# ============================================================
class Weapon:
    def __init__(self, name, damage, cooldown, color, speed=9,
                 pellets=1, spread=0):
        self.name, self.damage, self.cooldown = name, damage, cooldown
        self.color, self.speed = color, speed
        self.pellets, self.spread = pellets, math.radians(spread)


PISTOLET = Weapon("Pistolet", 1, 12, JAUNE)
LASER = Weapon("Laser", 2, 25, CYAN, speed=14)
FUSIL = Weapon("Fusil", 1, 35, ORANGE, speed=8, pellets=5, spread=10)
ECRASEMENT = Weapon("Écrasement", 2, 0, BLANC)      # saut sur la tête d'un monstre

# Armes du monde fantastique
ETINCELLE = Weapon("Étincelle", 1, 12, VIOLET)
BOULE_FEU = Weapon("Boule de feu", 2, 25, ORANGE, speed=11)
ARC = Weapon("Arc enchanté", 1, 32, VERT, speed=10, pellets=3, spread=12)

# Armes du monde spatial
BLASTER = Weapon("Blaster", 1, 10, CYAN, speed=11)
PLASMA = Weapon("Plasma", 3, 35, ROSE, speed=12)
RAFALE = Weapon("Rafale", 1, 30, BLANC, speed=10, pellets=5, spread=8)


class Bullet:
    def __init__(self, x, y, tx, ty, weapon=None, damage=1, color=JAUNE,
                 speed=9, angle_offset=0.0, power=1.0):
        angle = math.atan2(ty - y, tx - x) + angle_offset
        self.x, self.y = float(x), float(y)
        self.speed, self.direction = speed, angle      # vitesse et direction (énoncé)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.weapon, self.damage, self.color = weapon, damage, color
        self.power = power                 # TP6 : multiplicateur (pouvoir Attaque+)

    def update(self):
        self.x += self.vx
        self.y += self.vy

    def get_rect(self):
        return pygame.Rect(int(self.x) - 4, int(self.y) - 4, 8, 8)

    def is_out(self, area):
        return not area.colliderect(self.get_rect())


class EnemyBullet(Bullet):
    def __init__(self, x, y, tx, ty):
        super().__init__(x, y, tx, ty, None, 10, ROUGE, speed=5)


# ============================================================
#  DIP : calcul des dégâts (abstraction injectée dans le monstre)
# ============================================================
class DamageCalculator(ABC):
    @abstractmethod
    def compute(self, weapon):
        ...


class NormalDamage(DamageCalculator):
    def compute(self, weapon):
        return weapon.damage


class ResistantDamage(DamageCalculator):
    def __init__(self, resistant_to, factor=0.5):
        self.resistant_to, self.factor = resistant_to, factor

    def compute(self, weapon):
        return weapon.damage * (self.factor if weapon.name in self.resistant_to else 1)


class WeaknessDamage(DamageCalculator):
    def __init__(self, weak_to, factor=2):
        self.weak_to, self.factor = weak_to, factor

    def compute(self, weapon):
        return weapon.damage * (self.factor if weapon.name in self.weak_to else 1)


# ============================================================
#  Monstres (LSP : même contrat pour tous)
#  update(target_rect) -> liste de projectiles
#  take_damage(weapon) -> True si détruit
# ============================================================
class Monster(ABC):
    terrain = None                   # niveau 4 : grille de terre et de roche
    SIZE, COLOR, SPEED, HP, POINTS = 32, ROUGE, 2, 1, 10
    CONTACT_DAMAGE = 20
    DROP_MULT = 1.0
    FLYING = False
    ATTACK_TYPE = "melee"        # type d'attaque : melee / flying / ranged / shield
    SPRITE = "blob"              # aspect pour la vue : blob / zombie / dragon / robot

    def __init__(self, x, y, damage_calculator=None):
        self.rect = pygame.Rect(x, y, self.SIZE, self.SIZE)
        self.fx, self.fy = float(x), float(y)
        self.speed = float(self.SPEED)
        self.hp = self.max_hp = float(self.HP)
        self.points, self.color = self.POINTS, self.COLOR
        self.shield_up = False
        self.facing = -1
        self.attack_type = self.ATTACK_TYPE
        self.damage_calculator = damage_calculator or NormalDamage()

    def apply_difficulty(self, hp_factor, speed_factor):
        self.hp *= hp_factor
        self.max_hp = self.hp
        self.speed *= speed_factor

    def take_damage(self, weapon, power=1.0):
        self.hp -= self.damage_calculator.compute(weapon) * power
        return self.hp <= 0

    def _walk_towards(self, target, speed):
        """Marche sur le sol vers le joueur (déplacement horizontal)."""
        dx = target.centerx - self.rect.centerx
        if abs(dx) > 2:
            self.facing = 1 if dx > 0 else -1
            self.fx += self.facing * speed
        self.rect.x = round(self.fx)

    def _step_towards(self, target, speed, wave=0.0):
        """Vole vers le joueur (déplacement 2D)."""
        dx, dy = target.centerx - self.rect.centerx, target.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            ux, uy = dx / dist, dy / dist
            self.fx += ux * speed - uy * wave
            self.fy += uy * speed + ux * wave
            self.rect.x, self.rect.y = round(self.fx), round(self.fy)
        if dx:
            self.facing = 1 if dx > 0 else -1

    @abstractmethod
    def update(self, target_rect):
        ...


class NormalMonster(Monster):
    def update(self, target_rect):
        self._walk_towards(target_rect, self.speed)
        return []


class FastMonster(NormalMonster):
    SIZE, COLOR, SPEED, POINTS, CONTACT_DAMAGE = 24, ORANGE, 4, 20, 15


class StrongMonster(NormalMonster):
    """Gros, lent, 4 PV, résistant au pistolet."""
    SIZE, COLOR, SPEED, HP, POINTS = 48, VIOLET, 1, 4, 30
    CONTACT_DAMAGE, DROP_MULT = 30, 1.5

    def __init__(self, x, y):
        super().__init__(x, y, ResistantDamage({"Pistolet"}, 0.5))


class FlyingMonster(Monster):
    """Vole en zigzag, faible contre le laser."""
    ATTACK_TYPE = "flying"
    SIZE, COLOR, SPEED, HP, POINTS, FLYING = 30, BLEU_CLAIR, 2.5, 2, 25, True

    def __init__(self, x, y):
        super().__init__(x, y, WeaknessDamage({"Laser"}, 2))
        self.t = random.random() * 6

    def update(self, target_rect):
        self.t += 0.12
        self._step_towards(target_rect, self.speed, wave=math.sin(self.t) * 3)
        return []


class ImmobileMonster(Monster):
    """Tourelle : ne bouge pas, tire sur le joueur."""
    ATTACK_TYPE = "ranged"
    SIZE, COLOR, HP, POINTS, DROP_MULT = 40, GRIS, 3, 30, 1.5

    def __init__(self, x, y):
        super().__init__(x, y)
        self.cooldown = random.randint(30, 90)

    def update(self, target_rect):
        self.facing = 1 if target_rect.centerx > self.rect.centerx else -1
        self.cooldown -= 1
        if self.cooldown <= 0:
            self.cooldown = 100
            return [EnemyBullet(*self.rect.center, *target_rect.center)]
        return []


class ShieldedMonster(Monster):
    """Avance et active périodiquement un bouclier (invulnérable)."""
    ATTACK_TYPE = "shield"
    SIZE, COLOR, SPEED, HP, POINTS, DROP_MULT = 36, VERT, 1.5, 3, 40, 1.5

    def __init__(self, x, y):
        super().__init__(x, y)
        self.timer = random.randint(0, 100)

    def take_damage(self, weapon, power=1.0):
        return False if self.shield_up else super().take_damage(weapon, power)

    def update(self, target_rect):
        self.timer += 1
        self.shield_up = (self.timer % 180) < 80
        self._walk_towards(target_rect, self.speed)
        return []


# ============================================================
#  Nouveaux monstres du TP5 : Zombie, Dragon, Robot
# ============================================================
class FireBall(Bullet):
    """Boule de feu du dragon."""
    def __init__(self, x, y, tx, ty):
        super().__init__(x, y, tx, ty, None, 15, ORANGE, speed=4.5)


class LaserShot(Bullet):
    """Tir du robot."""
    def __init__(self, x, y, tx, ty):
        super().__init__(x, y, tx, ty, None, 12, CYAN, speed=6.5)


class Zombie(NormalMonster):
    """Lent, 3 PV, faible contre le feu. Il se relève une fois après sa mort."""
    SPRITE = "zombie"
    SIZE, COLOR, SPEED, HP, POINTS = 38, (110, 150, 90), 1.2, 3, 30
    CONTACT_DAMAGE, DROP_MULT = 25, 1.3

    def __init__(self, x, y):
        super().__init__(x, y, WeaknessDamage({"Boule de feu"}, 2))
        self.revived = False

    def take_damage(self, weapon, power=1.0):
        dead = super().take_damage(weapon, power)
        if dead and not self.revived:          # première mort : il se relève
            self.revived = True
            self.hp = self.max_hp / 2
            return False
        return dead


class Dragon(Monster):
    """Vole au-dessus du joueur et crache des boules de feu (résiste au feu)."""
    ATTACK_TYPE, SPRITE = "flying", "dragon"
    SIZE, COLOR, SPEED, HP, POINTS, FLYING = 44, (215, 85, 45), 1.6, 4, 45, True
    CONTACT_DAMAGE, DROP_MULT = 25, 2.0

    def __init__(self, x, y):
        super().__init__(x, y, ResistantDamage({"Boule de feu"}, 0.5))
        self.t = random.random() * 6
        self.cooldown = random.randint(60, 120)

    def update(self, target_rect):
        self.t += 0.06
        above = target_rect.move(0, -140)            # il plane au-dessus du joueur
        if math.hypot(above.centerx - self.rect.centerx,
                      above.centery - self.rect.centery) > 12:
            self._step_towards(above, self.speed, wave=math.sin(self.t) * 1.5)
        self.facing = 1 if target_rect.centerx > self.rect.centerx else -1
        self.cooldown -= 1
        if self.cooldown <= 0:
            self.cooldown = 140
            return [FireBall(*self.rect.center, *target_rect.center)]
        return []


class Robot(Monster):
    """Avance puis s'arrête à distance et tire (résiste au Blaster)."""
    ATTACK_TYPE, SPRITE = "ranged", "robot"
    SIZE, COLOR, SPEED, HP, POINTS = 40, (150, 165, 190), 1.6, 4, 40
    CONTACT_DAMAGE, DROP_MULT = 20, 1.5

    def __init__(self, x, y):
        super().__init__(x, y, ResistantDamage({"Blaster"}, 0.5))
        self.cooldown = random.randint(40, 100)

    def update(self, target_rect):
        dx = abs(target_rect.centerx - self.rect.centerx)
        if dx > 300:
            self._walk_towards(target_rect, self.speed)
        else:
            self.facing = 1 if target_rect.centerx > self.rect.centerx else -1
        self.cooldown -= 1
        if self.cooldown <= 0 and dx < 520:
            self.cooldown = 90
            return [LaserShot(*self.rect.center, *target_rect.center)]
        return []


# ============================================================
#  Niveau 4 : monstres des catacombes (même contrat que les autres)
# ============================================================
class Ghoul(Monster):
    """Goule : marche dans les galeries, tombe dans les trous, bute sur les murs."""
    SPRITE = "ghoul"
    SIZE, COLOR, SPEED, HP, POINTS = 34, (120, 140, 130), 1.3, 3, 35
    CONTACT_DAMAGE = 15

    def __init__(self, x, y):
        super().__init__(x, y)
        self.vy = 0.0

    def update(self, target_rect):
        dx = target_rect.centerx - self.rect.centerx
        if abs(dx) > 2:
            self.facing = 1 if dx > 0 else -1
            moved = self.rect.move(round(self.fx + self.facing * self.speed) - self.rect.x, 0)
            if self.terrain is None or not self.terrain.solid(moved):
                self.fx += self.facing * self.speed
                self.rect.x = round(self.fx)
        if self.terrain is not None:                     # gravité
            self.vy = min(self.vy + GRAVITY, MAX_FALL)
            moved = self.rect.move(0, round(self.fy + self.vy) - self.rect.y)
            if self.terrain.solid(moved):
                self.vy = 0.0
            else:
                self.fy += self.vy
                self.rect.y = round(self.fy)
        return []


class Spider(Monster):
    """Araignée : attend au plafond, puis descend le long de son fil."""
    SPRITE, ATTACK_TYPE = "spider", "ambush"
    SIZE, COLOR, SPEED, HP, POINTS = 28, (70, 40, 80), 3.0, 2, 30
    CONTACT_DAMAGE, DROP_REACH = 12, 130

    def __init__(self, x, y):
        super().__init__(x, y)
        self.anchor = None                               # point d'accroche du fil

    def update(self, target_rect):
        if self.anchor is None:
            self.anchor = self.rect.y
        near = (abs(target_rect.centerx - self.rect.centerx) < 90
                and target_rect.bottom > self.anchor)
        goal = min(target_rect.y, self.anchor + self.DROP_REACH) if near else self.anchor
        step = max(-self.speed / 2, min(self.speed, goal - self.fy))
        moved = self.rect.move(0, round(self.fy + step) - self.rect.y)
        if self.terrain is None or not self.terrain.solid(moved):
            self.fy += step
            self.rect.y = round(self.fy)
        return []


class Wraith(Monster):
    """Spectre : lent, il traverse la terre et la roche."""
    SPRITE, ATTACK_TYPE = "wraith", "flying"
    SIZE, COLOR, SPEED, HP, POINTS, FLYING = 32, (170, 220, 230), 1.0, 3, 45, True
    CONTACT_DAMAGE, DROP_MULT, SIGHT = 15, 1.5, 330

    def update(self, target_rect):
        if math.hypot(target_rect.centerx - self.rect.centerx,
                      target_rect.centery - self.rect.centery) < self.SIGHT:
            self._step_towards(target_rect, self.speed)
        return []


# ============================================================
#  Niveau 4 : terrain creusable (grille de cases)
# ============================================================
TILE = 40
AIR, EARTH, ROCK, CRYSTAL, GATE = 0, 1, 2, 3, 4
DIGGABLE = (EARTH, CRYSTAL)
SURFACE_ROWS = 14                    # nombre de rangées sous la surface


class Terrain:
    """Grille du sous-sol. La rangée 0 commence à la hauteur du sol (GROUND_Y).
    Les rangées négatives (au-dessus du sol) sont vides, sauf les « barrières » :
    des murailles qui montent jusqu'au ciel et obligent à passer par dessous."""

    def __init__(self, length):
        self.cols, self.rows = length // TILE, SURFACE_ROWS
        self.cells = [[EARTH] * self.cols for _ in range(self.rows)]
        for c in range(self.cols):
            self.cells[self.rows - 1][c] = ROCK          # fond indestructible
        self.barriers = {}                               # colonne -> ROCK ou GATE
        self.bottom = GROUND_Y + self.rows * TILE

    def fill(self, col0, col1, row0, row1, kind):
        for r in range(row0, row1 + 1):
            for c in range(col0, col1 + 1):
                self.cells[r][c] = kind

    def get(self, col, row):
        if not 0 <= col < self.cols:
            return ROCK
        if row < 0:
            return self.barriers.get(col, AIR)
        return self.cells[row][col] if row < self.rows else ROCK

    @staticmethod
    def span(rect):
        """Colonnes et rangées recouvertes par `rect`."""
        return (range(rect.left // TILE, (rect.right - 1) // TILE + 1),
                range((rect.top - GROUND_Y) // TILE, (rect.bottom - 1 - GROUND_Y) // TILE + 1))

    def solid(self, rect):
        cols, rows = self.span(rect)
        return any(self.get(c, r) != AIR for r in rows for c in cols)

    def solid_point(self, x, y):
        return self.get(int(x) // TILE, (int(y) - GROUND_Y) // TILE) != AIR

    def floor_under(self, rect, prev_bottom):
        """Dessus de la case sur laquelle `rect` vient de se poser (sinon None)."""
        if not self.solid(rect):
            return None
        top = GROUND_Y + ((rect.bottom - 1 - GROUND_Y) // TILE) * TILE
        return top if prev_bottom <= top + 1 else None

    def can_wall_jump(self, rect):
        """Un mur sous la surface touche le joueur à gauche ou à droite."""
        if rect.bottom <= GROUND_Y:
            return False
        return any(self.solid(rect.move(dx, 0)) for dx in (-8, 8))

    def dig(self, rect):
        """Casse les cases creusables sous `rect` ; renvoie la liste (col, row, type)."""
        cols, rows = self.span(rect)
        broken = []
        for r in rows:
            for c in cols:
                if 0 <= r < self.rows and self.get(c, r) in DIGGABLE:
                    broken.append((c, r, self.cells[r][c]))
                    self.cells[r][c] = AIR
        return broken

    def open_gate(self):
        for row in self.cells:
            for c, kind in enumerate(row):
                if kind == GATE:
                    row[c] = EARTH             # sous la porte : de la terre, pas un trou
        self.barriers = {c: k for c, k in self.barriers.items() if k != GATE}


class Stalactite:
    """Pic de pierre : tremble quand le joueur passe dessous, puis tombe."""
    WARNING = 35

    def __init__(self, x, y):
        self.rect = pygame.Rect(x - 8, y, 16, 30)
        self.timer, self.vy = 0, 0.0
        self.state = "hanging"           # hanging -> shaking -> falling

    def update(self, target):
        if self.state == "hanging":
            if (abs(target.centerx - self.rect.centerx) < 45
                    and self.rect.y < target.y < self.rect.y + 220):
                self.state = "shaking"
        elif self.state == "shaking":
            self.timer += 1
            if self.timer >= self.WARNING:
                self.state = "falling"
        else:
            self.vy = min(self.vy + 0.45, 11)
            self.rect.y += int(self.vy)


class Campfire:
    """Feu de camp : point de sauvegarde à l'intérieur du niveau."""
    def __init__(self, x, y):
        self.rect = pygame.Rect(x - 20, y - 36, 40, 36)
        self.lit = False


# ============================================================
#  Rewards : chacun sait s'appliquer au joueur
# ============================================================
class Reward(ABC):
    SIZE, LABEL, COLOR, LIFETIME = 22, "?", JAUNE, 600

    def __init__(self, x, y, value):
        self.rect = pygame.Rect(int(x - self.SIZE / 2), int(y - self.SIZE / 2),
                                self.SIZE, self.SIZE)
        self.type = type(self).__name__
        self.value = value
        self.timer = self.LIFETIME
        self.falls, self.vy = True, 0.0      # False = flotte (récompense posée)

    @abstractmethod
    def apply(self, player):
        """Applique l'effet, retourne le message à afficher."""


class HealthReward(Reward):
    LABEL, COLOR = "+", ROSE

    def apply(self, player):
        player.heal(self.value)
        return f"+{self.value} PV"


class ScoreReward(Reward):
    LABEL, COLOR = "$", JAUNE

    def apply(self, player):
        player.score += self.value
        return f"+{self.value} pts"


class WeaponReward(Reward):
    LABEL, COLOR = "W", ORANGE

    def apply(self, player):
        if player.unlock_weapon(self.value):
            return f"Arme : {self.value.name} !"
        player.score += 50
        return "+50 pts"


class SpeedReward(Reward):
    LABEL, COLOR = "S", VERT

    def apply(self, player):
        player.effects["speed"] = self.value
        return "Vitesse !"


class ShieldReward(Reward):
    LABEL, COLOR = "B", CYAN

    def apply(self, player):
        player.effects["shield"] = self.value
        return "Bouclier !"


# --- TP6 : rewards qui donnent un pouvoir temporaire (Decorator) ou des copies (Composite)
class InvincibleReward(Reward):
    LABEL, COLOR = "I", (255, 215, 0)

    def apply(self, player):
        player.add_ability(InvincibilityAbility, self.value)
        return f"Invincible {self.value // FPS} s !"


class HasteReward(Reward):
    LABEL, COLOR = "H", (120, 255, 150)

    def apply(self, player):
        player.add_ability(SpeedAbility, self.value)
        return f"Vitesse+ {self.value // FPS} s !"


class PowerReward(Reward):
    LABEL, COLOR = "F", (255, 90, 90)

    def apply(self, player):
        player.add_ability(AttackAbility, self.value)
        return f"Attaque+ {self.value // FPS} s !"


class DuplicateReward(Reward):
    LABEL, COLOR = "D", VIOLET

    def apply(self, player):
        if player.squad is None:
            player.score += 50
            return "+50 pts"
        player.squad.duplicate(2, self.value)
        return f"Copies {self.value // FPS} s !"


class MoonShardReward(Reward):
    """Fragment de lune : il en faut 3 pour ouvrir la porte du niveau 4."""
    SIZE, LABEL, COLOR = 28, "L", (190, 230, 255)

    def apply(self, player):
        player.shards += 1
        return f"Fragment de lune {player.shards}/{self.value} !"


# Variantes de rewards propres à chaque monde (même effet, autre aspect)
class PotionReward(HealthReward):          # monde fantastique
    LABEL = "P"


class GemReward(ScoreReward):              # monde fantastique
    LABEL, COLOR = "G", BLEU_CLAIR


class EnergyCellReward(HealthReward):      # monde spatial
    LABEL = "E"


class CrystalReward(ScoreReward):          # monde spatial
    LABEL, COLOR = "C", VIOLET


def placed_reward(cls, x, y, value):
    """Reward posé dans le niveau : il flotte et ne disparaît jamais."""
    reward = cls(x, y, value)
    reward.falls, reward.timer = False, 10 ** 9
    return reward


# ============================================================
#  PATTERN 1 - FACTORY METHOD : création des monstres
#  Chaque fabrique concrète redéfinit create_monster().
#  spawn() est commun : placement + difficulté.
# ============================================================
class MonsterFactory(ABC):
    MONSTER_CLASS = Monster          # sert à connaître la taille et le vol

    @abstractmethod
    def create_monster(self, x, y):
        """Méthode de fabrication (Factory Method)."""

    def spawn(self, x, hp_factor=1.0, speed_factor=1.0, rng=random):
        cls = self.MONSTER_CLASS
        y = rng.randint(120, GROUND_Y - 140) if cls.FLYING else GROUND_Y - cls.SIZE
        monster = self.create_monster(x, y)
        monster.apply_difficulty(hp_factor, speed_factor)
        return monster


class NormalMonsterFactory(MonsterFactory):
    MONSTER_CLASS = NormalMonster
    def create_monster(self, x, y): return NormalMonster(x, y)


class FastMonsterFactory(MonsterFactory):
    MONSTER_CLASS = FastMonster
    def create_monster(self, x, y): return FastMonster(x, y)


class StrongMonsterFactory(MonsterFactory):
    MONSTER_CLASS = StrongMonster
    def create_monster(self, x, y): return StrongMonster(x, y)


class FlyingMonsterFactory(MonsterFactory):
    MONSTER_CLASS = FlyingMonster
    def create_monster(self, x, y): return FlyingMonster(x, y)


class ImmobileMonsterFactory(MonsterFactory):
    MONSTER_CLASS = ImmobileMonster
    def create_monster(self, x, y): return ImmobileMonster(x, y)


class ShieldedMonsterFactory(MonsterFactory):
    MONSTER_CLASS = ShieldedMonster
    def create_monster(self, x, y): return ShieldedMonster(x, y)


class ZombieFactory(MonsterFactory):
    MONSTER_CLASS = Zombie
    def create_monster(self, x, y): return Zombie(x, y)


class DragonFactory(MonsterFactory):
    MONSTER_CLASS = Dragon
    def create_monster(self, x, y): return Dragon(x, y)


class RobotFactory(MonsterFactory):
    MONSTER_CLASS = Robot
    def create_monster(self, x, y): return Robot(x, y)


class GhoulFactory(MonsterFactory):
    MONSTER_CLASS = Ghoul
    def create_monster(self, x, y): return Ghoul(x, y)


class SpiderFactory(MonsterFactory):
    MONSTER_CLASS = Spider
    def create_monster(self, x, y): return Spider(x, y)


class WraithFactory(MonsterFactory):
    MONSTER_CLASS = Wraith
    def create_monster(self, x, y): return Wraith(x, y)


# ============================================================
#  PATTERN 2 - ABSTRACT FACTORY : les mondes
#  Un monde = une famille compatible : décor, monstres, armes, rewards.
# ============================================================
class WorldFactory(ABC):
    NAME, THEME = "", ""             # nom du monde et décor associé
    BONUS_WEAPON = None              # arme à trouver dans le niveau
    HEALTH_REWARD, SCORE_REWARD = HealthReward, ScoreReward

    def __init__(self):
        self._monsters = self.monster_factories()

    # --- produits que chaque monde doit fournir ---
    @abstractmethod
    def monster_factories(self):
        """dict : nom du monstre -> MonsterFactory."""

    @abstractmethod
    def create_weapons(self):
        """Armes de départ du joueur dans ce monde."""

    # --- opérations communes ---
    def create_builder(self):
        """Builder adapté à ce monde."""
        return ConcreteLevelBuilder()

    def monster_kinds(self):
        return list(self._monsters)

    def create_monster(self, kind, x, hp_factor=1.0, speed_factor=1.0, rng=random):
        if kind not in self._monsters:
            raise ValueError(f"Le monde « {self.NAME} » n'a pas de monstre « {kind} »")
        return self._monsters[kind].spawn(x, hp_factor, speed_factor, rng)

    def create_reward(self, kind, x, y):
        """Reward posé dans le niveau : "health", "score" ou "weapon"."""
        if kind == "health":
            return placed_reward(self.HEALTH_REWARD, x, y, 25)
        if kind == "score":
            return placed_reward(self.SCORE_REWARD, x, y, 20)
        if kind == "weapon":
            return placed_reward(WeaponReward, x, y, self.BONUS_WEAPON)
        if kind == "invincible":
            return placed_reward(InvincibleReward, x, y, INVINCIBLE_FRAMES)
        if kind == "haste":
            return placed_reward(HasteReward, x, y, ABILITY_FRAMES)
        if kind == "power":
            return placed_reward(PowerReward, x, y, ABILITY_FRAMES)
        if kind == "duplicate":
            return placed_reward(DuplicateReward, x, y, COPY_FRAMES)
        raise ValueError("Reward inconnu : " + kind)

    def drop_table(self):
        """(classe, poids, valeur, condition) : butin des monstres vaincus."""
        bonus = self.BONUS_WEAPON
        return [
            (self.HEALTH_REWARD, 3, 25, lambda p: p.health < p.MAX_HEALTH),
            (self.SCORE_REWARD, 4, 50, lambda p: True),
            (SpeedReward, 2, 360, lambda p: True),
            (ShieldReward, 2, 300, lambda p: True),
            (WeaponReward, 1, bonus, lambda p: bonus is not None and bonus not in p.weapons),
            # TP6 : pouvoirs temporaires et copies (rares)
            (InvincibleReward, 1, INVINCIBLE_FRAMES, lambda p: True),
            (HasteReward, 1, ABILITY_FRAMES, lambda p: True),
            (PowerReward, 1, ABILITY_FRAMES, lambda p: True),
            (DuplicateReward, 1, COPY_FRAMES, lambda p: p.squad is not None),
        ]

    def random_drop(self, x, y, player):
        options = [(c, w, v) for c, w, v, ok in self.drop_table() if ok(player)]
        cls, _, value = random.choices(options, weights=[o[1] for o in options])[0]
        return cls(x, y, value)


class ClassicWorldFactory(WorldFactory):
    """Monde de la chambre : les monstres et armes du TP4."""
    NAME, THEME, BONUS_WEAPON = "Monde classique", "sunset", FUSIL

    def monster_factories(self):
        return {"normal": NormalMonsterFactory(), "fast": FastMonsterFactory(),
                "strong": StrongMonsterFactory(), "flying": FlyingMonsterFactory(),
                "immobile": ImmobileMonsterFactory(), "shielded": ShieldedMonsterFactory()}

    def create_weapons(self):
        return [PISTOLET, LASER]


class FantasyWorldFactory(WorldFactory):
    """Monde fantastique : zombies, dragons, sorts et potions."""
    NAME, THEME, BONUS_WEAPON = "Monde fantastique", "night", ARC
    HEALTH_REWARD, SCORE_REWARD = PotionReward, GemReward

    def monster_factories(self):
        return {"zombie": ZombieFactory(), "dragon": DragonFactory(),
                "fast": FastMonsterFactory(), "shielded": ShieldedMonsterFactory()}

    def create_weapons(self):
        return [ETINCELLE, BOULE_FEU]


class SpaceWorldFactory(WorldFactory):
    """Monde spatial : robots, drones, blasters et cellules d'énergie."""
    NAME, THEME, BONUS_WEAPON = "Monde spatial", "space", RAFALE
    HEALTH_REWARD, SCORE_REWARD = EnergyCellReward, CrystalReward

    def monster_factories(self):
        return {"robot": RobotFactory(), "flying": FlyingMonsterFactory(),
                "immobile": ImmobileMonsterFactory(), "strong": StrongMonsterFactory()}

    def create_weapons(self):
        return [BLASTER, PLASMA]


RAYON = Weapon("Rayon lunaire", 2, 16, (200, 235, 255), speed=12)
FUSEE = Weapon("Feux follets", 1, 28, (130, 255, 190), speed=9, pellets=3, spread=12)


class UndergroundWorldFactory(WorldFactory):
    """Catacombes : goules, araignées, spectres, terrain creusable."""
    NAME, THEME, BONUS_WEAPON = "Monde souterrain", "abyss", FUSIL
    HEALTH_REWARD, SCORE_REWARD = PotionReward, GemReward

    def monster_factories(self):
        return {"ghoul": GhoulFactory(), "spider": SpiderFactory(), "wraith": WraithFactory()}

    def create_weapons(self):
        return [RAYON, FUSEE]

    def create_builder(self):
        return CavernLevelBuilder()


# ============================================================
#  PATTERN 3 - BUILDER : construction d'un niveau étape par étape
# ============================================================
class Level:
    """Produit : un niveau complet (décor, plateformes, monstres, rewards)."""
    def __init__(self):
        self.name, self.world, self.theme = "", None, ""
        self.length, self.flag_x = 0, 0
        self.platforms, self.monsters, self.rewards = [], [], []
        # éléments du niveau souterrain (vides pour les autres niveaux)
        self.terrain = None
        self.stalactites, self.campfires = [], []
        self.shards_needed = 0


class LevelBuilder(ABC):
    """Interface : les étapes de construction d'un niveau."""
    @abstractmethod
    def set_world(self, world, name): ...
    @abstractmethod
    def set_size(self, length): ...
    @abstractmethod
    def build_platforms(self, rng): ...
    @abstractmethod
    def place_monsters(self, config, rng): ...
    @abstractmethod
    def place_weapons(self): ...
    @abstractmethod
    def place_powerups(self): ...
    @abstractmethod
    def place_rewards(self): ...
    @abstractmethod
    def get_result(self): ...


class ConcreteLevelBuilder(LevelBuilder):
    def __init__(self):
        self.level = Level()
        self._taken = set()             # plateformes qui portent déjà un objet
        self.heals = 1                  # nombre de soins posés dans le niveau

    def set_world(self, world, name):
        """Choisit le monde : donne le décor (background) et la famille d'objets."""
        self.level.world, self.level.name = world, name
        self.level.theme = world.THEME

    def set_size(self, length):
        self.level.length = length
        self.level.flag_x = length - 150          # drapeau d'arrivée

    def build_platforms(self, rng):
        """Le sol (premier élément) + des plateformes flottantes."""
        self._rng = rng
        length = self.level.length
        plats = [pygame.Rect(0, GROUND_Y, length, HEIGHT - GROUND_Y)]
        x = 450
        while x < length - 700:
            w, h = rng.choice([100, 140, 180]), rng.choice([95, 115, 135])
            plats.append(pygame.Rect(x, GROUND_Y - h, w, 22))
            if rng.random() < 0.3:                 # une marche pour monter plus haut
                plats.append(pygame.Rect(x + w + 70, GROUND_Y - h - 95, 110, 22))
            x += w + rng.randint(280, 520)
        self.level.platforms = plats

    def place_monsters(self, config, rng):
        """Répartit les monstres sur toute la longueur (via la fabrique du monde)."""
        kinds, weights = zip(*config.monster_types)
        span = self.level.length - 1500
        for i in range(config.monster_count):
            x = 750 + int(span * (i + 0.5) / config.monster_count) + rng.randint(-60, 60)
            kind = rng.choices(kinds, weights=weights)[0]
            self.level.monsters.append(self.level.world.create_monster(
                kind, x, config.hp_factor, config.speed_factor, rng))

    def place_weapons(self):
        """L'arme bonus du monde est posée sur la 2e plateforme."""
        plats, world = self.level.platforms[1:], self.level.world
        if len(plats) > 1 and world.BONUS_WEAPON is not None:
            p = plats[1]
            self._taken.add(1)
            self.level.rewards.append(world.create_reward("weapon", p.centerx, p.top - 22))

    def place_powerups(self):
        """TP6 : 2 bonus seulement par niveau (tirés au hasard avec la graine du niveau)."""
        plats, world = self.level.platforms[1:], self.level.world
        free = [i for i in range(len(plats)) if i not in self._taken]
        kinds = self._rng.sample(["invincible", "duplicate", "power", "haste"], 2)
        for n, kind in enumerate(kinds):
            if not free:
                break
            i = free[min(len(free) - 1, int(len(free) * (n + 0.5) / len(kinds)))]
            if i in self._taken:
                continue
            self._taken.add(i)
            p = plats[i]
            self.level.rewards.append(world.create_reward(kind, p.centerx, p.top - 22))

    def place_rewards(self):
        """Des soins répartis dans le niveau, une pièce sur les autres plateformes."""
        plats, world = self.level.platforms[1:], self.level.world
        free = [i for i in range(len(plats)) if i not in self._taken]
        healing = set()
        for n in range(self.heals):
            target = self.level.length * (n + 1) / (self.heals + 1)
            left = [i for i in free if i not in healing]
            if left:
                healing.add(min(left, key=lambda i: abs(plats[i].centerx - target)))
        for i, p in enumerate(plats):
            if i in self._taken:
                continue
            kind = "health" if i in healing else "score"
            self.level.rewards.append(world.create_reward(kind, p.centerx, p.top - 22))

    def get_result(self):
        return self.level


class CavernLevelBuilder(ConcreteLevelBuilder):
    """Builder du niveau 4 : mêmes étapes, mais le plan des galeries est dessiné
    à la main pour que le niveau soit toujours traversable.
    Repères en cases : colonne = x // 40, rangée 0 = juste sous la surface."""

    CAMPFIRES = (5, 45, 88, 118)                   # colonnes des feux (en surface)
    SHARDS = ((18, 5), (63, 10), (103, 5))         # (colonne, rangée)

    @staticmethod
    def _pos(col, row):
        """Centre horizontal d'une case, et hauteur de son bord inférieur."""
        return col * TILE + TILE // 2, GROUND_Y + (row + 1) * TILE

    def build_platforms(self, rng):
        self._rng = rng
        t = self.level.terrain = Terrain(self.level.length)
        # cristaux dans la terre (creusables, ils rapportent des points)
        for r in range(1, t.rows - 2):
            for c in range(t.cols):
                if rng.random() < 0.045:
                    t.cells[r][c] = CRYSTAL
        for c in range(t.cols):                    # couche de roche irrégulière au fond
            if rng.random() < 0.5:
                t.cells[t.rows - 2][c] = ROCK

        # --- 1re muraille : galerie peu profonde ---
        for c in (30, 31, 32):
            t.barriers[c] = ROCK
        t.fill(30, 32, 0, 3, ROCK)
        t.fill(22, 41, 4, 5, AIR)                  # la galerie
        t.fill(15, 21, 4, 5, AIR)                  # niche du 1er fragment
        t.fill(38, 39, 0, 3, AIR)                  # puits de sortie
        t.fill(40, 41, 0, 2, AIR)                  # marche intermédiaire (rangée 3)
        t.fill(40, 41, 3, 5, EARTH)

        # --- 2e muraille : grande caverne profonde ---
        for c in (68, 69, 70):
            t.barriers[c] = ROCK
        t.fill(68, 70, 0, 7, ROCK)
        t.fill(56, 75, 8, 10, AIR)                 # la caverne
        t.fill(60, 66, 5, 7, AIR)                  # salle haute
        t.fill(73, 75, 5, 7, AIR)                  # départ de l'escalier
        t.fill(76, 78, 0, 7, AIR)                  # marche 1 (rangée 8)
        t.fill(79, 81, 0, 4, AIR)                  # marche 2 (rangée 5)
        t.fill(82, 84, 0, 1, AIR)                  # marche 3 (rangée 2)

        # --- crypte secrète sous le cimetière (il faut creuser) ---
        t.fill(100, 106, 4, 5, AIR)
        t.fill(98, 99, 7, 9, CRYSTAL)              # filon de cristaux

        # --- grande porte avant la sortie ---
        for c in (126, 127):
            t.barriers[c] = GATE
            t.fill(c, c, 0, t.rows - 2, GATE)

        # le « sol » n'est plus une plateforme : seules les pierres tombales en l'air restent
        self.level.platforms = [pygame.Rect(0, 10 ** 6, 1, 1)]
        for col, height in ((10, 100), (50, 110), (93, 100), (111, 115), (115, 190)):
            self.level.platforms.append(pygame.Rect(col * TILE, GROUND_Y - height, 110, 22))

        for col in self.CAMPFIRES:
            self.level.campfires.append(Campfire(col * TILE + TILE // 2, GROUND_Y))
        for col, row in ((26, 4), (35, 4), (62, 5), (66, 8), (72, 8), (102, 4)):
            self.level.stalactites.append(
                Stalactite(col * TILE + TILE // 2, GROUND_Y + row * TILE))

    def place_monsters(self, config, rng):
        plan = (("ghoul", 14, -1), ("wraith", 21, -3), ("spider", 28, 4), ("ghoul", 36, 5),
                ("ghoul", 49, -1), ("wraith", 54, -3), ("spider", 61, 5), ("ghoul", 59, 10),
                ("spider", 71, 8), ("ghoul", 73, 10), ("ghoul", 92, -1), ("wraith", 97, -2),
                ("spider", 104, 4), ("ghoul", 109, -1), ("wraith", 114, -3),
                ("ghoul", 121, -1), ("ghoul", 124, -1))
        for kind, col, row in plan:
            monster = self.level.world.create_monster(
                kind, col * TILE, config.hp_factor, config.speed_factor, rng)
            x, bottom = self._pos(col, row)
            monster.rect.centerx = x
            if isinstance(monster, Spider):        # accrochée au plafond
                monster.rect.top = GROUND_Y + row * TILE
            else:
                monster.rect.bottom = bottom
            monster.fx, monster.fy = float(monster.rect.x), float(monster.rect.y)
            monster.terrain = self.level.terrain
            self.level.monsters.append(monster)

    def _put(self, kind, col, row):
        x, bottom = self._pos(col, row)
        self.level.rewards.append(self.level.world.create_reward(kind, x, bottom - 18))

    def place_weapons(self):
        self._put("weapon", 24, 5)

    def place_powerups(self):
        self._put("invincible", 57, 10)
        self._put("power", 101, 5)
        self._put("duplicate", 119, -1)

    def place_rewards(self):
        for col, row in ((20, 5), (44, -1), (65, 10), (86, -1), (105, 5), (117, -1)):
            self._put("health", col, row)
        for col, row in ((16, 5), (34, 5), (58, 10), (67, 10), (80, 4), (100, 5)):
            self._put("score", col, row)
        needed = self.level.shards_needed = len(self.SHARDS)
        for col, row in self.SHARDS:
            x, bottom = self._pos(col, row)
            self.level.rewards.append(placed_reward(MoonShardReward, x, bottom - 20, needed))


class LevelDirector:
    """Connaît l'ordre des étapes ; le builder sait les réaliser."""
    def build(self, builder, config):
        rng = random.Random(config.seed)           # même niveau à chaque partie
        builder.set_world(config.world, config.name)
        builder.heals = config.heals
        builder.set_size(config.length)
        builder.build_platforms(rng)
        builder.place_monsters(config, rng)
        builder.place_weapons()
        builder.place_powerups()
        builder.place_rewards()
        return builder.get_result()


# ============================================================
#  OCP : les niveaux sont des données
# ============================================================
class LevelConfig:
    def __init__(self, name, length, monster_count, monster_types, world, seed,
                 hp_factor=1.0, speed_factor=1.0, reward_chance=0.3, spawn_every=0,
                 damage_factor=DAMAGE_FACTOR, heals=1,
                 theme=None, extra_monsters=(), extra_rewards=()):
        unknown = [k for k, _ in monster_types if k not in world.monster_kinds()]
        if unknown:
            raise ValueError(f"{name} : monstres absents du monde {world.NAME} : {unknown}")
        self.name, self.length = name, length         # length = longueur du monde (px)
        self.monster_count = monster_count
        self.monster_types = monster_types            # liste de (nom, poids)
        self.world, self.seed = world, seed           # famille d'objets + graine
        self.hp_factor, self.speed_factor = hp_factor, speed_factor
        self.reward_chance = reward_chance
        self.spawn_every = spawn_every               # renfort : 1 monstre toutes les N secondes
        self.damage_factor = damage_factor           # multiplie les dégâts reçus
        self.heals = heals                           # soins posés dans le niveau
        self.theme_name = theme                      # TP7 : décor imposé par le fichier (facultatif)
        self.extra_monsters = list(extra_monsters)   # TP7 : monstres ajoutés « à la main »
        self.extra_rewards = list(extra_rewards)     # TP7 : rewards ajoutés « à la main »

    @property
    def theme(self):                                   # le décor vient du fichier, sinon du monde
        return self.theme_name or self.world.THEME


# ============================================================
#  TP7 - RÉFLEXION : les niveaux sont lus dans des fichiers
#  levels/*.json décrit un niveau avec des NOMS (monde, monstres, rewards).
#  Le chargeur retrouve les classes par réflexion et crée les objets
#  seulement quand le niveau démarre. Ajouter un niveau = ajouter un fichier.
# ============================================================
class LevelLoader:
    # clés du fichier qui ne sont pas des paramètres de LevelConfig
    SPECIAL = {"order", "world", "monsters", "comment"}

    def __init__(self, folder=LEVEL_DIR, registry=REGISTRY):
        self.folder, self.registry = Path(folder), registry

    def discover(self):
        """Liste les fichiers de niveau, dans l'ordre du champ « order » (puis du nom)."""
        paths = []
        for path in sorted(self.folder.glob("*.json")):
            try:
                order = reflection.read_json(path).get("order", 10 ** 6)
            except reflection.ReflectionError as err:
                print("Niveau ignoré :", err)
                continue
            paths.append((order, path.name, path))
        return [p for _, _, p in sorted(paths)]

    def load(self, path):
        """Lit un fichier et fabrique le LevelConfig (le monde est créé par réflexion)."""
        path = Path(path)
        data = reflection.read_json(path)
        accepted = set(self.registry.parameters(LevelConfig))      # inspect.signature
        unknown = set(data) - accepted - self.SPECIAL
        if unknown:
            raise reflection.ReflectionError(
                f"{path.name} : clés inconnues {sorted(unknown)} (valides : {sorted(accepted)})")
        try:
            kwargs = {k: v for k, v in data.items() if k in accepted}
            kwargs["world"] = self.registry.create(data["world"], WorldFactory)
            kwargs["monster_types"] = list(data["monsters"].items())
            kwargs.pop("monsters", None)
            return LevelConfig(**kwargs)
        except KeyError as err:
            raise reflection.ReflectionError(f"{path.name} : il manque la clé {err}") from None
        except (reflection.ReflectionError, TypeError, ValueError) as err:
            raise reflection.ReflectionError(f"{path.name} : {err}") from err


# Liste des fichiers de niveau (les objets ne sont créés qu'au démarrage du niveau)
LEVELS = LevelLoader().discover()


# ============================================================
#  TP6 - PATTERN DECORATOR : pouvoirs temporaires du joueur
#  Composant : PlayerAbility. Composant concret : BaseAbility (aucun bonus).
#  Décorateurs : chaque pouvoir enveloppe le précédent et ajoute son effet.
#  Quand le temps est écoulé, le décorateur se retire de la chaîne.
# ============================================================
class PlayerAbility(ABC):
    """Interface commune au pouvoir de base et aux décorateurs."""
    @abstractmethod
    def speed_multiplier(self): ...
    @abstractmethod
    def damage_multiplier(self): ...
    @abstractmethod
    def is_invincible(self): ...
    @abstractmethod
    def tick(self): ...
    @abstractmethod
    def active(self): ...
    @abstractmethod
    def has(self, kind): ...
    @abstractmethod
    def refresh(self, kind, frames): ...


class BaseAbility(PlayerAbility):
    """Composant concret : le joueur sans pouvoir."""
    def speed_multiplier(self): return 1.0
    def damage_multiplier(self): return 1.0
    def is_invincible(self): return False
    def tick(self): return self
    def active(self): return []
    def has(self, kind): return False
    def refresh(self, kind, frames): pass


class AbilityDecorator(PlayerAbility):
    """Décorateur : enveloppe un autre pouvoir et lui délègue tout par défaut."""
    NAME = ""

    def __init__(self, inner, frames=ABILITY_FRAMES):
        self.inner, self.frames = inner, frames

    def speed_multiplier(self): return self.inner.speed_multiplier()
    def damage_multiplier(self): return self.inner.damage_multiplier()
    def is_invincible(self): return self.inner.is_invincible()

    def tick(self):
        """Renvoie le pouvoir à garder : soi-même, ou l'intérieur si le temps est fini."""
        self.inner = self.inner.tick()
        self.frames -= 1
        return self if self.frames > 0 else self.inner

    def active(self):
        return self.inner.active() + [(self.NAME, self.frames)]

    def has(self, kind):
        return isinstance(self, kind) or self.inner.has(kind)

    def refresh(self, kind, frames):
        if isinstance(self, kind):
            self.frames = frames
        else:
            self.inner.refresh(kind, frames)


class InvincibilityAbility(AbilityDecorator):
    NAME = "Invincible"
    def is_invincible(self): return True


class SpeedAbility(AbilityDecorator):
    NAME = "Vitesse+"
    def speed_multiplier(self): return self.inner.speed_multiplier() * 1.5


class AttackAbility(AbilityDecorator):
    NAME = "Attaque+"
    def damage_multiplier(self): return self.inner.damage_multiplier() * 2.0


# ============================================================
#  TP6 - PATTERN COMPOSITE : le joueur et ses copies
#  Composant : PlayerComponent. Feuilles : Player et CloneUnit.
#  Composite : PlayerGroup (un groupe peut contenir des joueurs ou d'autres groupes).
#  Le groupe se traite comme un seul joueur (update, tick) ou joueur par joueur.
# ============================================================
class PlayerComponent(ABC):
    @abstractmethod
    def units(self):
        """Liste à plat des joueurs individuels (feuilles)."""

    @abstractmethod
    def update(self, dx, jump, support, world_width):
        """Déplace le composant ; renvoie True si quelqu'un a sauté."""

    @abstractmethod
    def tick(self):
        """Fait avancer les compteurs (tir, effets, durée de vie)."""

    removable = False                 # True : le groupe retire ce composant

    def add(self, component):
        raise TypeError("Un joueur seul ne peut pas contenir d'autres joueurs")

    def remove(self, component):
        raise TypeError("Un joueur seul ne peut pas contenir d'autres joueurs")


# ============================================================
#  Joueur : position, vitesse, santé, arme, score + physique Mario
# ============================================================
class Player(PlayerComponent):
    MAX_HEALTH = 70
    WIDTH, HEIGHT = 30, 50

    def __init__(self, x, y, weapons=None, score=0):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.px, self.py = float(x), float(y)
        self.vy, self.kb = 0.0, 0.0           # vitesse verticale, recul
        self.on_ground, self.jump_held = False, False
        self.facing, self.walk_phase, self.moving = 1, 0.0, False
        self.base_speed = 4.5
        self.health = float(self.MAX_HEALTH)
        self.score = score
        self.cooldown = self.invincible = 0
        self.weapons = list(weapons) if weapons else [PISTOLET, LASER]
        self.weapon_index = 0
        self.effects = {}                     # "speed"/"shield" -> frames
        self.ability = BaseAbility()          # TP6 : chaîne de décorateurs
        self.squad = None                     # TP6 : groupe auquel il appartient
        self.terrain = None                   # niveau 4 : murs et plafonds solides
        self.shards = 0                       # niveau 4 : fragments de lune

    @property
    def weapon(self):
        return self.weapons[self.weapon_index]

    @property
    def speed(self):
        return (self.base_speed * (1.6 if "speed" in self.effects else 1)
                * self.ability.speed_multiplier())

    @property
    def shielded(self):
        return "shield" in self.effects

    def is_dead(self):
        return self.health <= 0

    def update_physics(self, dx, jump, support, world_width):
        """Marche, saut, gravité et atterrissage sur les plateformes."""
        self.moving = dx != 0 and self.on_ground
        if dx:
            self.facing = 1 if dx > 0 else -1
            self.walk_phase += 0.2
        old_x = self.rect.x
        self.px += dx * self.speed + self.kb
        self.kb = 0.0 if abs(self.kb) < 0.3 else self.kb * 0.85
        self.px = max(0.0, min(self.px, world_width - self.rect.w))
        if self.terrain is not None:           # mur : on s'arrête contre la case
            moved = self.rect.copy()
            moved.x = round(self.px)
            if self.terrain.solid(moved):
                if moved.x > old_x:
                    moved.right = (moved.right - 1) // TILE * TILE
                else:
                    moved.left = (moved.left // TILE + 1) * TILE
                if self.terrain.solid(moved):
                    moved.x = old_x
                self.px = float(moved.x)
            self.rect.x = round(self.px)

        jumped = False
        if jump and self.on_ground and not self.jump_held:
            self.vy = JUMP_SPEED
            self.on_ground = False
            jumped = True
        elif (jump and not self.jump_held and self.terrain is not None
              and self.terrain.can_wall_jump(self.rect)):
            self.vy = JUMP_SPEED * 0.85        # saut mural : on ne reste jamais coincé
            jumped = True
        self.jump_held = jump
        if not jump and self.vy < -4:          # saut court si on relâche
            self.vy = -4

        prev_bottom = self.rect.bottom
        self.vy = min(self.vy + GRAVITY, MAX_FALL)
        self.py += self.vy
        self.rect.topleft = (round(self.px), round(self.py))
        self.on_ground = False
        if self.vy < 0 and self.terrain is not None and self.terrain.solid(self.rect):
            _, rows = self.terrain.span(self.rect)         # plafond
            self.rect.top = GROUND_Y + (rows.start + 1) * TILE
            self.py, self.vy = float(self.rect.y), 0.0
        if self.vy >= 0:
            top = support(self.rect, prev_bottom)
            if top is not None:
                self.rect.bottom = top
                self.py, self.vy = float(self.rect.y), 0.0
                self.on_ground = True
        return jumped

    def select_weapon(self, index):
        if 0 <= index < len(self.weapons):
            self.weapon_index = index

    def unlock_weapon(self, weapon):
        if weapon in self.weapons:
            return False
        self.weapons.append(weapon)
        self.weapon_index = len(self.weapons) - 1
        return True

    def hit(self, amount):
        """True si les dégâts sont réellement appliqués."""
        if self.invincible > 0 or self.shielded or self.ability.is_invincible():
            return False
        self.health -= amount
        self.invincible = 60
        return True

    def heal(self, amount):
        self.health = min(self.MAX_HEALTH, self.health + amount)

    def tick(self):
        self.cooldown = max(0, self.cooldown - 1)
        self.invincible = max(0, self.invincible - 1)
        for name in list(self.effects):
            self.effects[name] -= 1
            if self.effects[name] <= 0:
                del self.effects[name]
        self.ability = self.ability.tick()        # les pouvoirs expirent seuls

    # ---------- Decorator : ajouter un pouvoir temporaire ----------
    def add_ability(self, kind, frames=ABILITY_FRAMES):
        """Enveloppe le pouvoir actuel dans un nouveau décorateur (ou relance le temps)."""
        if self.ability.has(kind):
            self.ability.refresh(kind, frames)
        else:
            self.ability = kind(self.ability, frames)

    # ---------- Composite : le joueur est une feuille ----------
    def units(self):
        return [self]

    def update(self, dx, jump, support, world_width):
        return self.update_physics(dx, jump, support, world_width)


class CloneUnit(Player):
    """Copie du joueur (feuille du Composite) : suit le chef, saute et tire avec lui.
    Elle partage l'arme et les pouvoirs du chef. Un coup la fait disparaître."""

    def __init__(self, leader, offset):
        super().__init__(leader.rect.x + offset, leader.rect.y, leader.weapons)
        self.leader, self.offset, self.alive = leader, offset, True
        self.px, self.py = leader.px + offset, leader.py

    @property
    def weapon(self):
        return self.leader.weapon

    @property
    def speed(self):
        return self.leader.speed

    @property
    def shielded(self):
        return self.leader.shielded or self.leader.ability.is_invincible()

    @property
    def removable(self):
        return not self.alive

    def is_dead(self):
        return not self.alive

    def hit(self, amount=0):
        if self.shielded:
            return False
        self.alive = False
        return True

    def update_physics(self, dx, jump, support, world_width):
        terrain = self.leader.terrain
        if terrain is not None:               # galeries : jamais à l'intérieur d'un mur
            self.rect.topleft = (self.leader.rect.x + self.offset, self.leader.rect.y)
            if terrain.solid(self.rect):
                self.rect.x = self.leader.rect.x
            self.px, self.py = float(self.rect.x), float(self.rect.y)
            self.facing, self.moving = self.leader.facing, self.leader.moving
            self.walk_phase, self.on_ground = self.leader.walk_phase, self.leader.on_ground
            return False
        self.px = self.leader.px + self.offset          # reste en formation
        super().update_physics(0, jump, support, world_width)
        self.facing, self.moving = self.leader.facing, self.leader.moving
        self.walk_phase = self.leader.walk_phase
        return False                                    # le son de saut = celui du chef

    def tick(self):
        self.cooldown = max(0, self.cooldown - 1)


class PlayerGroup(PlayerComponent):
    """Composite : contient des joueurs et/ou d'autres groupes."""

    def __init__(self, name, frames=None):
        self.name, self.frames = name, frames       # frames : durée de vie (None = permanent)
        self.children = []

    def add(self, component):
        self.children.append(component)

    def remove(self, component):
        self.children.remove(component)

    def units(self):
        out = []
        for child in self.children:
            out.extend(child.units())
        return out

    def update(self, dx, jump, support, world_width):
        jumped = False
        for child in self.children:                  # même ordre à tous : le chef d'abord
            jumped = child.update(dx, jump, support, world_width) or jumped
        return jumped

    def tick(self):
        for child in self.children:
            child.tick()
        self.children = [c for c in self.children if not c.removable]
        if self.frames:                              # groupe temporaire
            self.frames -= 1
            if self.frames <= 0:
                self.children.clear()

    def describe(self, level=0):
        """Arbre du groupe en texte (pour la démonstration)."""
        pad = "  " * level
        lines = [f"{pad}[Groupe] {self.name}" + (f" ({self.frames // FPS} s)" if self.frames else "")]
        for child in self.children:
            if isinstance(child, PlayerGroup):
                lines.extend(child.describe(level + 1))
            else:
                lines.append(f"{pad}  - {type(child).__name__}")
        return lines


class Squad(PlayerGroup):
    """Le groupe du joueur : [joueur principal, groupe temporaire des copies]."""

    def __init__(self, player):
        super().__init__("Escouade")
        self.main = player
        self.copies = PlayerGroup("Copies", frames=0)
        self.add(player)
        self.add(self.copies)
        player.squad = self

    def duplicate(self, count=2, frames=COPY_FRAMES):
        """Fait apparaître des copies pour `frames` images (ou relance le temps)."""
        if not self.copies.children:
            for offset in (-45, 45, -90, 90)[:count]:
                self.copies.add(CloneUnit(self.main, offset))
        self.copies.frames = frames

    def clones(self):
        return self.copies.units()

    @property
    def copies_seconds(self):
        return self.copies.frames // FPS if self.copies.children else 0


# ============================================================
#  TP6 - PATTERN FACADE : changer le thème du jeu en un seul appel
#  Sous-systèmes : décor, joueur, monstres, projectiles, rewards, sons.
#  Le client (contrôleur) appelle seulement ThemeFacade.select(...)
#  ou next_theme() ; la façade configure tous les sous-systèmes.
# ============================================================
class ThemeStyle:
    """Les données d'un thème (une valeur par sous-système)."""
    def __init__(self, label, background=None, robe=(255, 105, 180),
                 robe_dark=(224, 78, 150), hair=(120, 66, 34), monster_tint=None,
                 bullet=None, reward_shape="circle", music=None):
        self.label, self.background = label, background
        self.robe, self.robe_dark, self.hair = robe, robe_dark, hair
        self.monster_tint, self.bullet = monster_tint, bullet
        self.reward_shape, self.music = reward_shape, music


THEME_STYLES = {
    "auto": ThemeStyle("Automatique (selon le monde)"),
    "classic": ThemeStyle("Coucher de soleil", "sunset", music="music_classic"),
    "fantasy": ThemeStyle("Nuit enchantée", "night", robe=(150, 90, 220),
                          robe_dark=(118, 64, 190), hair=(70, 50, 110),
                          monster_tint=(150, 90, 220), bullet=(210, 150, 255),
                          reward_shape="diamond", music="music_fantasy"),
    "space": ThemeStyle("Espace", "space", robe=(60, 200, 230), robe_dark=(40, 160, 200),
                        hair=(225, 225, 245), monster_tint=(60, 220, 255),
                        bullet=CYAN, reward_shape="square", music="music_space"),
    "dawn": ThemeStyle("Aube", "dawn", robe=(255, 150, 70), robe_dark=(225, 115, 45),
                       hair=(150, 90, 50), monster_tint=(255, 190, 120),
                       bullet=(255, 225, 150), reward_shape="diamond",
                       music="music_menu"),
}


class BackgroundLook:                 # sous-système 1 : décor
    def apply(self, style):
        self.name = style.background           # None = suit le monde du niveau


class PlayerLook:                     # sous-système 2 : joueur
    def apply(self, style):
        self.palette = (style.robe, style.robe_dark, style.hair)


class MonsterLook:                    # sous-système 3 : monstres
    def apply(self, style):
        self.tint = style.monster_tint         # None = couleur d'origine


class BulletLook:                     # sous-système 4 : projectiles du joueur
    def apply(self, style):
        self.color = style.bullet              # None = couleur de l'arme


class RewardLook:                     # sous-système 5 : récompenses
    def apply(self, style):
        self.shape = style.reward_shape


class SoundLook:                      # sous-système 6 : musique
    def apply(self, style):
        self.music = style.music               # None = musique du monde


class ThemeFacade:
    """Interface unique pour changer l'apparence de tout le jeu."""
    ORDER = ["auto", "classic", "fantasy", "space", "dawn"]

    def __init__(self):
        self.background_look, self.player_look = BackgroundLook(), PlayerLook()
        self.monster_look, self.bullet_look = MonsterLook(), BulletLook()
        self.reward_look, self.sound_look = RewardLook(), SoundLook()
        self._parts = (self.background_look, self.player_look, self.monster_look,
                       self.bullet_look, self.reward_look, self.sound_look)
        self.current = "auto"
        self.select("auto")

    @property
    def label(self):
        return THEME_STYLES[self.current].label

    def select(self, name):
        """Applique le thème `name` à tous les sous-systèmes d'un seul coup."""
        style = THEME_STYLES[name]
        self.current = name
        for part in self._parts:
            part.apply(style)
        return style.label

    def next_theme(self):
        i = (self.ORDER.index(self.current) + 1) % len(self.ORDER)
        return self.select(self.ORDER[i])


# ============================================================
#  Plateau de jeu : monde, collisions, niveaux, score, caméra
#  Le contrôleur envoie des commandes, la vue lit l'état.
# ============================================================
class GameModel:

    def __init__(self, levels=None):
        self.loader = LevelLoader()                 # TP7 : lecture des niveaux (Réflexion)
        self.campaign = self.levels = levels or LEVELS
        self.themes = ThemeFacade()                 # TP6 : Façade du thème
        self.director = LevelDirector()
        self.high_score = 0
        self.new_game()

    # ---------- niveaux ----------
    def new_game(self):
        self.level_index = 0
        self.checkpoint = {"score": 0}
        self.load_level()

    def load_level(self):
        """Construit le niveau avec le Builder, puis place le joueur."""
        source = self.levels[self.level_index]
        # TP7 : un fichier est lu et transformé en objets à ce moment-là (Réflexion)
        cfg = self.config = source if isinstance(source, LevelConfig) else self.loader.load(source)
        level = self.level = self.director.build(cfg.world.create_builder(), cfg)
        self._place_extras(level, cfg)
        self.world = level.world
        self.length, self.flag_x = level.length, level.flag_x
        self.platforms = level.platforms
        self.monsters, self.rewards = level.monsters, level.rewards
        # armes de départ = celles du monde du niveau
        self.player = Player(100, GROUND_Y - Player.HEIGHT,
                             self.world.create_weapons(), self.checkpoint["score"])
        self.squad = Squad(self.player)             # TP6 : Composite (joueur + copies)
        # niveau souterrain
        self.terrain = self.player.terrain = level.terrain
        self.stalactites, self.campfires = level.stalactites, level.campfires
        self.shards_needed = level.shards_needed
        self.respawn_point = None
        self.dig_cooldown = 0
        self.camera_y = 0.0
        self.bullets, self.enemy_bullets, self.messages = [], [], []
        self.sound_events = []
        self.kills = 0
        self.camera_x = 0.0
        self.spawn_timer = 0
        self.input_dx, self.input_jump = 0, False

    # ---------- TP7 : objets créés à partir de leur nom ----------
    def use_levels(self, levels):
        """Remplace la liste des niveaux (ex. le niveau du tutoriel) et recommence."""
        self.levels = levels
        self.new_game()

    def make_monster(self, class_name, x, y=None):
        """Crée un monstre à partir du NOM de sa classe (ex. \"Dragon\")."""
        cls = REGISTRY.find_class(class_name, Monster)
        if y is None:
            y = random.randint(120, GROUND_Y - 140) if cls.FLYING else GROUND_Y - cls.SIZE
        monster = cls(x, y)
        monster.terrain = getattr(self, "terrain", None)
        return monster

    def make_reward(self, class_name, x, y=None, value=None):
        """Crée un reward posé à partir du NOM de sa classe (la valeur peut être un nom de constante)."""
        cls = REGISTRY.find_class(class_name, Reward)
        return placed_reward(cls, x, GROUND_Y - 30 if y is None else y, REGISTRY.value(value))

    def _place_extras(self, level, cfg):
        for spec in cfg.extra_monsters:
            monster = self.make_monster(spec["class"], spec["x"], spec.get("y"))
            monster.terrain = level.terrain
            level.monsters.append(monster)
        for spec in cfg.extra_rewards:
            level.rewards.append(self.make_reward(
                spec["class"], spec["x"], spec.get("y"), spec.get("value")))

    @property
    def background_theme(self):
        """Décor affiché : celui du thème choisi, sinon celui du monde (TP6).
        Les catacombes gardent toujours leur propre décor."""
        if self.config.theme == "abyss":
            return "abyss"
        return self.themes.background_look.name or self.config.theme

    def choose_theme(self, name):
        """Choix du thème au début : un seul appel à la Façade."""
        return self.themes.select(name)

    def next_level(self):
        self.level_index += 1
        self.load_level()

    def is_last_level(self):
        return self.level_index == len(self.levels) - 1

    @property
    def level_won(self):
        return self.player.rect.right >= self.flag_x

    def finish_level(self):
        self.checkpoint = {"score": self.player.score}
        self.bullets.clear()
        self.enemy_bullets.clear()
        self.record_score()
        self._sound("win")

    def record_score(self):
        self.high_score = max(self.high_score, self.player.score)

    # ---------- monde ----------
    def _support_y(self, rect, prev_bottom):
        """Hauteur de la plateforme sur laquelle `rect` atterrit (sinon None)."""
        if self.terrain is not None:
            top = self.terrain.floor_under(rect, prev_bottom)
            if top is not None:
                return top
        for p in self.platforms:
            if (rect.right > p.left + 4 and rect.left < p.right - 4
                    and prev_bottom <= p.top + 1 and rect.bottom >= p.top):
                return p.top
        return None

    @property
    def view_rect(self):
        """Zone visible (un peu élargie) : les projectiles sortis disparaissent."""
        return pygame.Rect(int(self.camera_x) - 80, int(self.camera_y) - 100,
                           WIDTH + 160, HEIGHT + 200)

    # ---------- commandes ----------
    def set_input(self, dx, jump):
        self.input_dx, self.input_jump = dx, jump

    def select_weapon(self, index):
        self.player.select_weapon(index)

    def nearest_monster(self, origin=None):
        """Monstre visible le plus proche (pour l'auto-visée)."""
        p, cam = origin or self.player.rect, self.camera_x
        visible = [m for m in self.monsters
                   if cam - 40 < m.rect.centerx < cam + WIDTH + 40
                   and self._can_see(p.center, m.rect.center)]
        return min(visible, default=None,
                   key=lambda m: math.hypot(m.rect.centerx - p.centerx,
                                            m.rect.centery - p.centery))

    def _can_see(self, a, b):
        """Auto-visée : pas de tir à travers la terre."""
        if self.terrain is None:
            return True
        steps = int(math.hypot(b[0] - a[0], b[1] - a[1]) // 16) + 1
        return not any(self.terrain.solid_point(a[0] + (b[0] - a[0]) * i / steps,
                                                a[1] + (b[1] - a[1]) * i / steps)
                       for i in range(1, steps))

    # ---------- niveau 4 : creuser, feux de camp ----------
    def dig(self, direction):
        """Creuse "down" (sous les pieds), "front" (devant) ou "up" (au-dessus)."""
        p = self.player
        if self.terrain is None or p.is_dead() or self.dig_cooldown > 0:
            return False
        r = p.rect
        if direction == "down":
            zone = pygame.Rect(r.x, r.bottom, r.w, 2)
        elif direction == "up":
            zone = pygame.Rect(r.x, r.y - 10, r.w, 10)
        else:
            zone = pygame.Rect(r.right if p.facing > 0 else r.left - 10, r.y, 10, r.h)
        broken = self.terrain.dig(zone)
        if not broken:
            return False
        self.dig_cooldown = 14
        for col, row, kind in broken:
            if kind == CRYSTAL:
                p.score += 15
                self._message("+15 cristal", col * TILE, GROUND_Y + row * TILE, CYAN)
        self._sound("hit")
        return True

    @property
    def can_respawn(self):
        return self.respawn_point is not None

    def respawn(self, heal=True):
        """Retour au dernier feu de camp (la terre creusée et les fragments restent)."""
        if not self.can_respawn:
            return False
        p = self.player
        p.rect.midbottom = self.respawn_point
        p.px, p.py = float(p.rect.x), float(p.rect.y)
        p.vy = p.kb = 0.0
        if heal:
            p.health, p.invincible = float(p.MAX_HEALTH), 120
        self.enemy_bullets.clear()
        self.bullets.clear()
        self.camera_x = max(0.0, min(p.rect.centerx - WIDTH * 0.4, self.length - WIDTH))
        self.camera_y = 0.0
        for monster in self.monsters[:]:           # pas de monstre posé sur le feu
            if abs(monster.rect.centerx - p.rect.centerx) < 160 and monster.rect.bottom <= GROUND_Y:
                self.monsters.remove(monster)
        return True

    def _update_cavern(self):
        p = self.player
        self.dig_cooldown = max(0, self.dig_cooldown - 1)
        # la caméra descend avec le joueur
        target = max(0.0, min(p.rect.centery - HEIGHT * 0.6, self.terrain.bottom - HEIGHT))
        self.camera_y += (target - self.camera_y) * 0.15
        for fire in self.campfires:
            if not fire.lit and p.rect.colliderect(fire.rect):
                fire.lit = True
                self.respawn_point = fire.rect.midbottom
                p.heal(p.MAX_HEALTH)
                self._message("Feu allumé : sauvegarde", fire.rect.x - 40, fire.rect.y - 20,
                              ORANGE, 90)
                self._sound("pickup")
        for s in self.stalactites[:]:
            s.update(p.rect)
            if s.state != "falling":
                continue
            if s.rect.colliderect(p.rect):
                self._hurt_player(12, 0.0)
                self.stalactites.remove(s)
            elif self.terrain.solid_point(s.rect.centerx, s.rect.bottom):
                self.stalactites.remove(s)
        if self.shards_needed and p.shards >= self.shards_needed and self.terrain.barriers:
            if GATE in self.terrain.barriers.values():
                self.terrain.open_gate()
                self._message("La grande porte s'ouvre !", p.rect.x - 60, p.rect.y - 40,
                              JAUNE, 150)
                self._sound("spawn")

    def fire(self, target=None):
        """Tire vers target (x, y monde), sinon vers le monstre proche ou tout droit."""
        p = self.player
        if p.is_dead() or p.cooldown > 0:
            return False
        for unit in self.squad.units():            # Composite : tout le groupe tire
            self._fire_unit(unit, target)
        self._sound("shoot")
        return True

    def _fire_unit(self, unit, target):
        """Un joueur du groupe tire. Sans cible, chacun vise son monstre le plus proche."""
        aim = target
        if aim is None:
            nearest = self.nearest_monster(unit.rect)
            aim = nearest.rect.center if nearest else (
                unit.rect.centerx + unit.facing * 200, unit.rect.centery)
        if abs(aim[0] - unit.rect.centerx) > 10:
            unit.facing = 1 if aim[0] > unit.rect.centerx else -1
        origin = (unit.rect.centerx + unit.facing * 14, unit.rect.y + 24)
        w = unit.weapon
        power = self.player.ability.damage_multiplier()     # Decorator : Attaque+
        for i in range(w.pellets):
            offset = (i - (w.pellets - 1) / 2) * w.spread
            self.bullets.append(Bullet(*origin, *aim, w, w.damage,
                                       w.color, w.speed, offset, power))
        unit.cooldown = w.cooldown

    def spawn_monster(self, kind=None):
        """Crée un monstre à la demande, devant le joueur (Factory Method).

        `kind` : "zombie", "dragon", "robot"... Sans argument, un type est
        tiré au hasard parmi ceux du niveau. Plusieurs types peuvent donc
        coexister dans la même partie."""
        if len(self.monsters) >= MAX_MONSTERS or self.player.is_dead():
            return None
        if kind is None:
            kinds, weights = zip(*self.config.monster_types)
            kind = random.choices(kinds, weights=weights)[0]
        if self.terrain is not None:               # sous terre, seul un spectre peut surgir
            kind = "wraith"
        x = min(self.player.rect.centerx + 520 + random.randint(-40, 80),
                self.length - 200)
        if self.terrain is not None:
            x = min(self.player.rect.centerx + 280, self.length - 200)
        monster = self.world.create_monster(kind, x, self.config.hp_factor,
                                            self.config.speed_factor)
        if self.terrain is not None:
            monster.rect.bottom = self.player.rect.y - 20
            monster.fy = float(monster.rect.y)
            monster.terrain = self.terrain
        self.monsters.append(monster)
        self._message(f"{type(monster).__name__} !", monster.rect.centerx,
                      monster.rect.y - 10, ROUGE, 60)
        self._sound("spawn")
        return monster

    # ---------- événements internes ----------
    def _sound(self, name):
        self.sound_events.append(name)

    def pop_sounds(self):
        """Retourne et vide la file des événements sonores en attente."""
        events, self.sound_events = self.sound_events, []
        return events

    def _message(self, text, x, y, color=BLANC, ttl=45):
        self.messages.append([text, x, y, color, ttl])

    def _kill_monster(self, monster):
        self.player.score += monster.points
        self.kills += 1
        self.monsters.remove(monster)
        self._message(f"+{monster.points}", *monster.rect.center, JAUNE)
        self._sound("kill")
        if random.random() < min(1.0, self.config.reward_chance * monster.DROP_MULT):
            self.rewards.append(self.world.random_drop(*monster.rect.center, self.player))

    def _hurt_player(self, damage, kb, vy=None):
        p = self.player
        if p.hit(damage * self.config.damage_factor):
            p.kb = kb
            if vy is not None:
                p.vy, p.on_ground = vy, False
            self._sound("lose" if p.is_dead() else "hurt")

    def _hit_clone(self, clone):
        """Une copie touchée disparaît (le joueur principal n'est pas blessé)."""
        if clone.hit():
            self._message("Copie perdue", clone.rect.x, clone.rect.y - 10, ROSE, 50)
            self._sound("hurt")

    def _touch_monster(self, monster):
        """Contact : sauter sur la tête = écraser, sinon on est blessé (recul)."""
        p = self.player
        if p.vy > 1 and p.rect.bottom - monster.rect.top < 22:
            p.vy, p.on_ground = -9.0, False
            p.invincible = max(p.invincible, 15)
            self._sound("stomp")
            if monster.take_damage(ECRASEMENT):
                self._kill_monster(monster)
        else:
            kb = 9.0 if p.rect.centerx > monster.rect.centerx else -9.0
            self._hurt_player(monster.CONTACT_DAMAGE, kb, vy=-6.0)

    # ---------- boucle de mise à jour ----------
    def update(self):
        p = self.player
        self.squad.tick()                           # compteurs, pouvoirs, durée des copies
        if self.config.spawn_every:                 # renforts automatiques (Factory Method)
            self.spawn_timer += 1
            if self.spawn_timer >= self.config.spawn_every * FPS:
                self.spawn_timer = 0
                self.spawn_monster()
        if self.squad.update(self.input_dx, self.input_jump, self._support_y, self.length):
            self._sound("jump")

        # Caméra : suit le joueur vers l'avant ET vers l'arrière
        target = p.rect.centerx - WIDTH * 0.4
        self.camera_x += (target - self.camera_x) * 0.15
        self.camera_x = max(0.0, min(self.camera_x, self.length - WIDTH))

        # Interaction : les monstres proches bougent / attaquent
        for monster in self.monsters:
            if abs(monster.rect.centerx - p.rect.centerx) <= ACTIVE_RANGE:
                if self.terrain is not None and abs(monster.rect.centery - p.rect.centery) > 380:
                    continue                               # trop haut / trop bas : il dort
                self.enemy_bullets.extend(monster.update(p.rect))
                if self.terrain is None and monster.rect.bottom > GROUND_Y:   # jamais sous le sol
                    monster.rect.bottom = GROUND_Y
                    monster.fy = float(monster.rect.y)

        for monster in self.monsters[:]:                  # monstre <-> joueur
            if p.rect.colliderect(monster.rect):
                self._touch_monster(monster)

        for clone in self.squad.clones():                 # monstre <-> copies
            for monster in self.monsters:
                if clone.rect.colliderect(monster.rect):
                    self._hit_clone(clone)
                    break

        view = self.view_rect
        for eb in self.enemy_bullets[:]:                  # tir ennemi -> joueur
            eb.update()
            if eb.is_out(view):
                self.enemy_bullets.remove(eb)
            elif eb.get_rect().colliderect(p.rect):
                self.enemy_bullets.remove(eb)
                self._hurt_player(eb.damage, -5.0 * p.facing)
            else:
                for clone in self.squad.clones():         # tir ennemi -> copie
                    if eb.get_rect().colliderect(clone.rect):
                        self.enemy_bullets.remove(eb)
                        self._hit_clone(clone)
                        break

        if p.is_dead():
            return

        for bullet in self.bullets[:]:                    # balle -> monstre
            bullet.update()
            if bullet.is_out(view) or (self.terrain is not None
                                       and self.terrain.solid_point(bullet.x, bullet.y)):
                self.bullets.remove(bullet)
                continue
            for monster in self.monsters[:]:
                if bullet.get_rect().colliderect(monster.rect):
                    self.bullets.remove(bullet)
                    if monster.take_damage(bullet.weapon, bullet.power):
                        self._kill_monster(monster)
                    else:
                        self._sound("hit")
                    break

        for reward in self.rewards[:]:                    # rewards
            reward.timer -= 1
            buried = self.terrain is not None and self.terrain.solid(reward.rect)
            if reward.falls and not buried:               # tombe jusqu'au sol
                prev = reward.rect.bottom
                reward.vy = min(reward.vy + 0.5, 10)
                reward.rect.y += int(reward.vy)
                top = self._support_y(reward.rect, prev)
                if top is not None:
                    reward.rect.bottom, reward.vy = top, 0.0
            if reward.timer <= 0:
                self.rewards.remove(reward)
            elif p.rect.colliderect(reward.rect):
                self._message(reward.apply(p), *reward.rect.center, CYAN, 70)
                self.rewards.remove(reward)
                self._sound("pickup")

        if self.terrain is not None:
            self._update_cavern()

        for m in self.messages:                           # textes flottants
            m[2] -= 1
            m[4] -= 1
        self.messages = [m for m in self.messages if m[4] > 0]