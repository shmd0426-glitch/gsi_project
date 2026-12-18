"""VUE : lit l'état du modèle et dessine. Ne modifie jamais le modèle.

Décor en couches (parallaxe) : plus une couche est loin, plus elle défile
lentement, ce qui donne l'effet de profondeur des jeux vidéo.
"""
import math
import random
from pathlib import Path

import pygame

from model import (AIR, CRYSTAL, EARTH, GATE, ROCK, THEME_STYLES, TILE, NormalMonster, BLANC, CYAN,
                   GRIS, GROUND_Y, HEIGHT, JAUNE, NOIR, ORANGE, ROSE, ROUGE, VERT, WIDTH)

# ============================================================
#  Thèmes de décor (un par niveau)
# ============================================================
THEMES = {
    "sunset": dict(seed=11, sky=((70, 45, 120), (225, 95, 110), (255, 190, 110)),
                   far=(132, 76, 130), mid=(98, 56, 112), trees_far=(74, 44, 98),
                   trees=(48, 30, 74), grass=(112, 205, 88), grass_dark=(70, 150, 70),
                   dirt=(128, 82, 60), dirt_dark=(94, 60, 48), cloud=(255, 190, 160),
                   body="sun", body_color=(255, 200, 110), body_pos=(570, 330),
                   stars=0, fireflies=0),
    "night": dict(seed=22, sky=((6, 8, 34), (22, 28, 78), (58, 62, 120)),
                  far=(34, 44, 98), mid=(24, 32, 78), trees_far=(18, 26, 66),
                  trees=(10, 14, 42), grass=(58, 150, 105), grass_dark=(36, 105, 84),
                  dirt=(66, 52, 70), dirt_dark=(46, 36, 54), cloud=(90, 100, 160),
                  body="moon", body_color=(240, 240, 215), body_pos=(630, 105),
                  stars=110, fireflies=26),
    "dawn": dict(seed=33, sky=((84, 104, 178), (238, 150, 172), (255, 222, 156)),
                 far=(158, 126, 176), mid=(116, 104, 156), trees_far=(88, 90, 136),
                 trees=(56, 66, 108), grass=(124, 210, 116), grass_dark=(80, 160, 90),
                 dirt=(134, 94, 76), dirt_dark=(100, 68, 58), cloud=(255, 215, 200),
                 body="sun", body_color=(255, 238, 170), body_pos=(230, 385),
                 stars=30, fireflies=12),
    # Monde spatial (TP5)
    "space": dict(seed=44, sky=((2, 2, 14), (18, 8, 48), (60, 24, 96)),
                  far=(52, 36, 110), mid=(36, 26, 84), trees_far=(28, 22, 70),
                  trees=(16, 12, 44), grass=(120, 90, 200), grass_dark=(80, 60, 150),
                  dirt=(60, 56, 84), dirt_dark=(40, 38, 62), cloud=(110, 70, 170),
                  body="moon", body_color=(235, 170, 255), body_pos=(600, 120),
                  stars=220, fireflies=18),
}

PEAU, CHEVEUX = (255, 214, 170), (120, 66, 34)
ROBE, ROBE_FONCEE = (255, 105, 180), (224, 78, 150)
CHAUSSURE, CONTOUR = (160, 34, 66), (70, 35, 50)


def _gradient(top, mid, bottom):
    surf = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        a, b, k = (top, mid, t / 0.55) if t < 0.55 else (mid, bottom, (t - 0.55) / 0.45)
        pygame.draw.line(surf, tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3)),
                         (0, y), (WIDTH, y))
    return surf


def _lerp(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


# ============================================================
#  Décor : ciel, astre, nuages, montagnes, forêt, sol
# ============================================================
class Background:
    def __init__(self, name):
        th = self.th = THEMES[name]
        rng = random.Random(th["seed"])
        self.sky = self._make_sky(rng)
        self.far = self._ridge(1400, 365, [(2, 55, 0.4), (5, 22, 1.7), (11, 8, 2.9)],
                               th["far"], pointy=True)
        self.mid = self._ridge(1100, 430, [(1, 34, 2.1), (3, 18, 0.6), (7, 7, 1.1)],
                               th["mid"])
        self.trees_far = self._forest(900, GROUND_Y + 2, 55, 85, (46, 70), th["trees_far"], rng)
        self.trees = self._forest(1000, GROUND_Y + 6, 85, 140, (60, 110), th["trees"], rng)
        self.clouds = [(rng.randint(0, WIDTH + 400), rng.randint(40, 230),
                        rng.choice([0.7, 1.0, 1.4])) for _ in range(7)]
        self.cloud_img = self._cloud(th["cloud"])
        self.flies = [(rng.randint(0, WIDTH), rng.randint(250, GROUND_Y - 20),
                       rng.random() * 6.3) for _ in range(th["fireflies"])]
        self.glow = pygame.Surface((14, 14), pygame.SRCALPHA)
        for r in range(7, 0, -1):
            pygame.draw.circle(self.glow, (255, 240, 150, 30 + (7 - r) * 28), (7, 7), r)

    # ----- fabrication des couches -----
    def _make_sky(self, rng):
        th = self.th
        sky = _gradient(*th["sky"])
        for _ in range(th["stars"]):
            x, y = rng.randrange(WIDTH), rng.randrange(0, 330)
            c = rng.choice([(255, 255, 255), (200, 210, 255), (255, 240, 200)])
            sky.set_at((x, y), c)
            if rng.random() < 0.25:
                pygame.draw.circle(sky, c, (x, y), 1)
        x, y = th["body_pos"]
        glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for r in range(130, 40, -6):
            pygame.draw.circle(glow, (*th["body_color"], min(120, int(10 + (130 - r) * 1.1))),
                               (x, y), r)
        sky.blit(glow, (0, 0))
        pygame.draw.circle(sky, th["body_color"], (x, y), 40)
        if th["body"] == "moon":                          # cratères
            for dx, dy, r in [(-12, -8, 8), (14, 10, 6), (-4, 18, 5), (16, -14, 4)]:
                pygame.draw.circle(sky, (205, 205, 185), (x + dx, y + dy), r)
        return sky

    def _ridge(self, T, base, waves, color, pointy=False):
        surf = pygame.Surface((T, HEIGHT), pygame.SRCALPHA)
        pts = [(0, HEIGHT)]
        for x in range(0, T + 1, 6):
            y = base
            for freq, amp, ph in waves:
                s = math.sin(2 * math.pi * freq * x / T + ph)
                y += -amp * abs(s) if pointy else amp * s
            pts.append((x, y))
        pts.append((T, HEIGHT))
        pygame.draw.polygon(surf, color, pts)
        return surf

    def _forest(self, T, base, hmin, hmax, gap, color, rng):
        surf = pygame.Surface((T, HEIGHT), pygame.SRCALPHA)
        x = rng.randint(0, 30)
        while x < T:
            h = rng.randint(hmin, hmax)
            for ox in (0, -T, T):                          # boucle sans coupure
                cx, w = x + ox, h * 0.5
                pygame.draw.rect(surf, color, (cx - 3, base - 14, 6, 14))
                for i in range(3):
                    top = base - h + i * h * 0.22
                    wi = w * (0.55 + 0.25 * i)
                    pygame.draw.polygon(surf, color, [(cx, top), (cx - wi / 2, top + h * 0.4),
                                                      (cx + wi / 2, top + h * 0.4)])
            x += rng.randint(*gap)
        return surf

    def _cloud(self, color):
        surf = pygame.Surface((170, 60), pygame.SRCALPHA)
        c = (*color, 150)
        for cx, cy, w, h in [(40, 38, 70, 34), (80, 28, 76, 40), (122, 38, 66, 32),
                             (85, 42, 130, 26)]:
            pygame.draw.ellipse(surf, c, (cx - w // 2, cy - h // 2, w, h))
        return surf

    # ----- affichage -----
    @staticmethod
    def _tile(screen, surf, factor, cam):
        T = surf.get_width()
        x = -int(cam * factor) % T - T
        while x < WIDTH:
            screen.blit(surf, (x, 0))
            x += T

    def draw(self, screen, cam, t):
        screen.blit(self.sky, (0, 0))
        span = WIDTH + 400
        for cx, cy, scale in self.clouds:
            sx = (cx - cam * 0.1 - t * 0.25 * scale) % span - 200
            img = self.cloud_img if scale == 1.0 else pygame.transform.rotozoom(self.cloud_img, 0, scale)
            screen.blit(img, (sx, cy))
        self._tile(screen, self.far, 0.08, cam)
        self._tile(screen, self.mid, 0.2, cam)
        self._tile(screen, self.trees_far, 0.35, cam)
        self._tile(screen, self.trees, 0.6, cam)
        for bx, by, ph in self.flies:                       # lucioles
            fx = (bx - cam * 0.7 + math.sin(t * 0.02 + ph) * 25) % WIDTH
            fy = by + math.sin(t * 0.035 + ph) * 18
            if math.sin(t * 0.07 + ph * 3) > -0.3:
                screen.blit(self.glow, (fx - 7, fy - 7))


# ============================================================
#  Poupée dessinée en pixels (animée : marche, saut)
# ============================================================
def _blob(s, color, center, r):
    pygame.draw.circle(s, CONTOUR, center, r + 1)
    pygame.draw.circle(s, color, center, r)


def _limb(s, color, a, b, width):
    pygame.draw.line(s, CONTOUR, a, b, width + 2)
    pygame.draw.line(s, color, a, b, width)


def build_doll(phase=0.0, airborne=False, robe=ROBE, robe_dark=ROBE_FONCEE, hair=CHEVEUX):
    """Retourne l'image de la poupée tournée vers la droite (60x76)."""
    s = pygame.Surface((60, 76), pygame.SRCALPHA)
    cx = 30
    swing = 0 if airborne else math.sin(phase) * 7
    b = 0 if airborne else int(-abs(math.sin(phase)) * 2)      # petit rebond
    foot = 73

    # Jambes (celle de derrière en premier)
    if airborne:
        legs = [((cx - 4, 54 + b), (cx - 10, 66)), ((cx + 4, 54 + b), (cx + 8, 64))]
    else:
        legs = [((cx - 3, 54 + b), (cx - 3 - swing, foot - 4)),
                ((cx + 4, 54 + b), (cx + 4 + swing, foot - 4))]
    for a, e in legs:
        _limb(s, PEAU, a, e, 4)
        pygame.draw.ellipse(s, CONTOUR, (e[0] - 6, e[1] - 1, 13, 8))
        pygame.draw.ellipse(s, CHAUSSURE, (e[0] - 5, e[1], 11, 6))

    # Bras arrière
    back = (cx - 9 + swing * 0.9, 53 + b) if not airborne else (cx - 14, 40 + b)
    _limb(s, PEAU, (cx - 6, 43 + b), back, 4)

    # Robe : jupe + ruban + volants
    pygame.draw.polygon(s, CONTOUR, [(cx - 8, 38 + b), (cx + 8, 38 + b),
                                     (cx + 19, 60 + b), (cx - 19, 60 + b)])
    pygame.draw.polygon(s, robe, [(cx - 7, 39 + b), (cx + 7, 39 + b),
                                  (cx + 17, 59 + b), (cx - 17, 59 + b)])
    pygame.draw.polygon(s, robe_dark, [(cx - 12, 51 + b), (cx + 12, 51 + b),
                                         (cx + 17, 59 + b), (cx - 17, 59 + b)])
    for i in range(5):                                           # volant festonné
        pygame.draw.circle(s, (255, 170, 215), (cx - 16 + i * 8, 59 + b), 4)
    pygame.draw.rect(s, (255, 235, 120), (cx - 8, 42 + b, 16, 4))   # ceinture
    for dx, dy in [(-6, 50), (4, 47), (9, 55), (-10, 56)]:           # petits pois
        pygame.draw.circle(s, (255, 255, 255), (cx + dx, dy + b), 1)

    # Bras avant (tend l'arme vers l'avant)
    _limb(s, PEAU, (cx + 6, 43 + b), (cx + 17, 46 + b), 4)

    # Cheveux arrière + couettes avec nœuds
    _blob(s, hair, (cx, 24 + b), 17)
    for px in (cx - 16, cx + 15):
        _blob(s, hair, (px, 34 + b), 6)
        pygame.draw.polygon(s, ROUGE, [(px, 29 + b), (px - 6, 24 + b), (px - 6, 33 + b)])
        pygame.draw.polygon(s, ROUGE, [(px, 29 + b), (px + 6, 24 + b), (px + 6, 33 + b)])
        pygame.draw.circle(s, (255, 90, 90), (px, 29 + b), 2)

    # Visage (légèrement tourné vers la droite)
    _blob(s, PEAU, (cx + 1, 28 + b), 13)
    for ex in (cx + 3, cx + 11):
        pygame.draw.ellipse(s, BLANC, (ex - 3, 24 + b, 7, 9))
        pygame.draw.ellipse(s, (60, 90, 170), (ex - 1, 26 + b, 5, 7))
        pygame.draw.circle(s, NOIR, (ex + 1, 29 + b), 1)
        pygame.draw.circle(s, BLANC, (ex, 26 + b), 1)
    pygame.draw.circle(s, (255, 150, 150), (cx + 13, 33 + b), 2)
    pygame.draw.circle(s, (255, 150, 150), (cx - 2, 33 + b), 2)
    pygame.draw.arc(s, ROUGE, (cx + 4, 31 + b, 8, 6), 3.5, 5.9, 1)

    # Frange
    pygame.draw.ellipse(s, CONTOUR, (cx - 14, 10 + b, 29, 15))
    pygame.draw.ellipse(s, hair, (cx - 13, 11 + b, 27, 13))
    for dx in (-8, 0, 8):
        pygame.draw.polygon(s, hair, [(cx + dx - 4, 20 + b), (cx + dx + 4, 20 + b),
                                         (cx + dx, 26 + b)])
    return s


# ============================================================
#  Décor et obscurité du niveau 4 (les catacombes)
# ============================================================
def _glow(radius, color, strength):
    """Halo coloré (transparent au bord)."""
    s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for i in range(12, 0, -1):
        pygame.draw.circle(s, (*color, int(strength * (13 - i) / 12)),
                           (radius, radius), int(radius * i / 12))
    return s


def _light(radius):
    """Trou dans l'obscurité : son alpha est soustrait au voile noir."""
    s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for i in range(16, 0, -1):
        pygame.draw.circle(s, (0, 0, 0, min(255, int(290 * (17 - i) / 16))),
                           (radius, radius), int(radius * i / 16))
    return s


class CavernRenderer:
    def __init__(self):
        rng = random.Random(66)
        self.sky = self._make_sky(rng)
        self.hills = self._make_hills(rng)
        self.forest = self._make_dead_forest(rng)
        self.deep = self._make_deep_wall(rng)
        self.tiles = {kind: [self._make_tile(kind, rng) for _ in range(4)]
                      for kind in (EARTH, ROCK, CRYSTAL, GATE)}
        self.graves = [(x + rng.randint(-40, 40), rng.choice(["stone", "cross", "stone", "skull"]))
                       for x in range(120, 5600, 170)]
        self.mist = self._make_mist(rng)
        self.lights = {r: _light(r) for r in (45, 70, 110, 175)}
        self.glows = {"fire": _glow(60, (255, 130, 40), 110),
                      "crystal": _glow(32, (70, 220, 255), 80),
                      "shard": _glow(44, (190, 220, 255), 130),
                      "wraith": _glow(34, (140, 255, 220), 90)}
        self.veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.small = pygame.font.SysFont(None, 22)

    # ---------- fabrication des images ----------
    def _make_sky(self, rng):
        s = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            k = y / HEIGHT
            pygame.draw.line(s, (int(8 + 60 * k * k), int(4 + 10 * k), int(18 + 30 * k)),
                             (0, y), (WIDTH, y))
        for _ in range(90):
            s.set_at((rng.randrange(WIDTH), rng.randrange(300)), (170, 150, 180))
        halo = _glow(150, (200, 30, 40), 130)
        s.blit(halo, (610 - 150, 130 - 150))
        pygame.draw.circle(s, (205, 60, 55), (610, 130), 52)          # lune de sang
        for dx, dy, r in ((-18, -12, 11), (16, 14, 9), (-6, 24, 6), (22, -18, 5)):
            pygame.draw.circle(s, (165, 40, 45), (610 + dx, 130 + dy), r)
        return s

    def _make_hills(self, rng):
        T = 1200
        s = pygame.Surface((T, HEIGHT), pygame.SRCALPHA)
        pts = [(0, HEIGHT)]
        for x in range(0, T + 1, 8):
            y = 400 - 45 * math.sin(2 * math.pi * 2 * x / T) - 18 * math.sin(2 * math.pi * 7 * x / T)
            pts.append((x, y))
        pts.append((T, HEIGHT))
        pygame.draw.polygon(s, (30, 14, 36), pts)
        for cx in (260, 880):                                        # manoirs en ruine
            pygame.draw.rect(s, (30, 14, 36), (cx - 40, 300, 80, 120))
            for tx, h in ((-52, 130), (28, 165)):
                pygame.draw.rect(s, (30, 14, 36), (cx + tx, 420 - h, 24, h))
                pygame.draw.polygon(s, (30, 14, 36), [(cx + tx - 6, 420 - h), (cx + tx + 12, 385 - h),
                                                      (cx + tx + 30, 420 - h)])
            for wx, wy in ((-20, 325), (10, 345), (35, 285)):        # fenêtres allumées
                pygame.draw.rect(s, (230, 150, 50), (cx + wx, wy, 7, 11))
        return s

    def _make_dead_forest(self, rng):
        T = 1000
        s = pygame.Surface((T, HEIGHT), pygame.SRCALPHA)
        color = (14, 8, 18)

        def branch(x, y, angle, length, width):
            ex, ey = x + math.cos(angle) * length, y + math.sin(angle) * length
            pygame.draw.line(s, color, (x, y), (ex, ey), max(1, width))
            if length > 14:
                for da in (-0.6, 0.5):
                    branch(ex, ey, angle + da + rng.uniform(-0.3, 0.3), length * 0.68, width - 2)

        for x in range(60, T - 60, 150):
            branch(x + rng.randint(-30, 30), GROUND_Y + 4, -math.pi / 2 + rng.uniform(-0.15, 0.15),
                   rng.randint(50, 78), 9)
        return s

    def _make_deep_wall(self, rng):
        """Fond des galeries (ce qu'on voit là où la terre a été creusée)."""
        s = pygame.Surface((400, 400))
        s.fill((24, 18, 30))
        for _ in range(90):
            w = rng.randint(14, 60)
            shade = rng.randint(-6, 8)
            pygame.draw.ellipse(s, (28 + shade, 21 + shade, 36 + shade),
                                (rng.randrange(400 - w), rng.randrange(370), w, w // 2))
        for _ in range(5):                                           # vieux crânes
            x, y = rng.randint(20, 370), rng.randint(20, 370)
            pygame.draw.circle(s, (74, 68, 66), (x, y), 8)
            pygame.draw.rect(s, (74, 68, 66), (x - 4, y + 5, 9, 6))
            for ex in (-3, 4):
                pygame.draw.circle(s, (20, 14, 24), (x + ex, y), 2)
        return s

    def _make_tile(self, kind, rng):
        s = pygame.Surface((TILE, TILE))
        if kind in (EARTH, CRYSTAL):
            s.fill((72, 48, 44))
            for _ in range(14):
                pygame.draw.circle(s, rng.choice([(58, 38, 36), (90, 62, 52)]),
                                   (rng.randrange(TILE), rng.randrange(TILE)), rng.randint(1, 4))
            pygame.draw.rect(s, (52, 34, 34), (0, 0, TILE, TILE), 1)
            if kind == CRYSTAL:
                for bx in (9, 20, 30):
                    h = rng.randint(12, 24)
                    pts = [(bx - 5, 33), (bx, 33 - h), (bx + 5, 33)]
                    pygame.draw.polygon(s, (60, 200, 230), pts)
                    pygame.draw.line(s, (200, 250, 255), (bx, 33 - h), (bx, 31), 1)
        elif kind == ROCK:
            s.fill((62, 60, 76))
            pygame.draw.polygon(s, (84, 82, 100), [(2, 2), (24, 3), (14, 18), (3, 22)])
            pygame.draw.polygon(s, (46, 44, 60), [(38, 38), (12, 36), (26, 20), (37, 14)])
            pygame.draw.rect(s, (30, 28, 42), (0, 0, TILE, TILE), 2)
        else:                                                        # porte runique
            s.fill((46, 28, 52))
            for x in (8, 20, 32):
                pygame.draw.line(s, (24, 14, 30), (x, 0), (x, TILE), 4)
            pygame.draw.circle(s, (170, 90, 220), (20, 20), 7, 2)
            pygame.draw.line(s, (170, 90, 220), (20, 8), (20, 32), 2)
        return s

    def _make_mist(self, rng):
        s = pygame.Surface((WIDTH, 90), pygame.SRCALPHA)
        for _ in range(70):
            w, h = rng.randint(90, 200), rng.randint(18, 40)
            x, y = rng.randint(0, WIDTH - w), rng.randint(20, 90 - h)
            blob = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(blob, (150, 140, 180, 16), (0, 0, w, h))
            s.blit(blob, (x, y))
        return s

    # ---------- monde ----------
    @staticmethod
    def _tile_layer(screen, surf, offset_x, y):
        T = surf.get_width()
        x = -int(offset_x) % T - T
        while x < WIDTH:
            screen.blit(surf, (x, y))
            x += T

    def draw_world(self, screen, m, cam, cy, t):
        terrain = m.terrain
        ground = GROUND_Y - cy
        screen.blit(self.sky, (0, 0))
        self._tile_layer(screen, self.hills, cam * 0.1, -int(cy * 0.5))
        self._tile_layer(screen, self.forest, cam * 0.5, -int(cy * 0.9))
        for i in range(6):                                           # chauves-souris
            x = (i * 190 + t * (1.2 + i % 3 * 0.4) - cam * 0.2) % (WIDTH + 100) - 50
            y = 90 + i * 27 + math.sin(t * 0.05 + i) * 20 - cy * 0.5
            w = math.sin(t * 0.35 + i) * 6
            pygame.draw.polygon(screen, (6, 3, 10), [(x - 11, y - w), (x - 3, y), (x, y - 3),
                                                     (x + 3, y), (x + 11, y - w), (x, y + 4)])

        # fond des galeries
        screen.set_clip(pygame.Rect(0, max(0, ground), WIDTH, HEIGHT))
        for y in range(ground, HEIGHT, 400):
            if y > -400:
                self._tile_layer(screen, self.deep, cam * 0.8, y)
        screen.set_clip(None)

        # cases visibles (les murailles continuent au-dessus du sol)
        first_row = (cy - GROUND_Y) // TILE
        for row in range(first_row, first_row + HEIGHT // TILE + 2):
            for col in range(cam // TILE, (cam + WIDTH) // TILE + 1):
                kind = terrain.get(col, row)
                if kind == AIR or row >= terrain.rows or col >= terrain.cols:
                    continue
                x, y = col * TILE - cam, GROUND_Y + row * TILE - cy
                screen.blit(self.tiles[kind][(col * 7 + row * 13) % 4], (x, y))
                if row == 0 and col not in terrain.barriers:         # herbe morte
                    pygame.draw.rect(screen, (62, 74, 62), (x, y, TILE, 7))
                    for bx in range(2, TILE, 9):
                        pygame.draw.line(screen, (88, 100, 80), (x + bx, y + 2),
                                         (x + bx + 3, y - 7 - (col + bx) % 5), 2)

        self._draw_graves(screen, m, cam, ground)
        self._draw_signs(screen, m, cam, cy)
        for plat in m.platforms[1:]:                                 # dalles flottantes
            r = plat.move(-cam, -cy)
            pygame.draw.rect(screen, (20, 14, 26), r.inflate(4, 4), border_radius=6)
            pygame.draw.rect(screen, (88, 84, 104), r, border_radius=5)
            pygame.draw.line(screen, (130, 126, 148), (r.x + 4, r.y + 3), (r.right - 4, r.y + 3), 3)
        for fire in m.campfires:
            self._draw_fire(screen, fire, cam, cy, t)
        for s in m.stalactites:
            shake = (t % 4 - 2) if s.state == "shaking" else 0
            r = s.rect.move(-cam + shake, -cy)
            pygame.draw.polygon(screen, (150, 140, 165),
                                [(r.x, r.y), (r.right, r.y), (r.centerx, r.bottom)])
            pygame.draw.line(screen, (200, 190, 215), (r.x + 4, r.y + 2), (r.centerx, r.bottom - 4), 2)
        self._draw_flag(screen, m, cam, cy, t)

    def _draw_graves(self, screen, m, cam, ground):
        for x, kind in self.graves:
            sx = x - cam
            col = x // TILE
            if not -40 < sx < WIDTH + 40 or m.terrain.get(col, 0) != EARTH or col in m.terrain.barriers:
                continue
            if kind == "stone":
                pygame.draw.rect(screen, (74, 72, 90), (sx - 13, ground - 34, 26, 34),
                                 border_radius=11)
                for dy in (22, 15):
                    pygame.draw.line(screen, (40, 38, 54), (sx - 7, ground - dy),
                                     (sx + 7, ground - dy), 2)
            elif kind == "cross":
                pygame.draw.rect(screen, (74, 72, 90), (sx - 3, ground - 38, 7, 38))
                pygame.draw.rect(screen, (74, 72, 90), (sx - 13, ground - 29, 27, 7))
            else:
                pygame.draw.circle(screen, (180, 174, 160), (sx, ground - 8), 8)
                pygame.draw.rect(screen, (180, 174, 160), (sx - 4, ground - 4, 9, 5))
                for ex in (-3, 4):
                    pygame.draw.circle(screen, (20, 10, 20), (sx + ex, ground - 8), 2)

    def _draw_signs(self, screen, m, cam, cy):
        for col, text in ((24, "Creuse ici : S"), (58, "Descends : S"), (101, "Un secret dort ici"),
                          (123, "3 fragments")):
            x, y = col * TILE - cam, GROUND_Y - cy
            if not -90 < x < WIDTH + 90:
                continue
            label = self.small.render(text, True, (230, 210, 180))
            board = label.get_rect(center=(x, y - 52)).inflate(14, 10)
            pygame.draw.rect(screen, (70, 46, 34), (x - 3, y - 42, 6, 42))
            pygame.draw.rect(screen, (92, 62, 44), board, border_radius=4)
            screen.blit(label, label.get_rect(center=board.center))

    def _draw_fire(self, screen, fire, cam, cy, t):
        r = fire.rect.move(-cam, -cy)
        if not -60 < r.x < WIDTH + 60:
            return
        pygame.draw.line(screen, (90, 58, 40), (r.x + 6, r.bottom - 2), (r.right - 6, r.bottom - 9), 6)
        pygame.draw.line(screen, (70, 44, 32), (r.x + 6, r.bottom - 9), (r.right - 6, r.bottom - 2), 6)
        if fire.lit:
            for color, w, h in (((255, 100, 30), 11, 28), ((255, 200, 60), 6, 18)):
                flick = math.sin(t * 0.3 + w) * 4
                pygame.draw.polygon(screen, color, [(r.centerx - w, r.bottom - 7),
                                                    (r.centerx + flick, r.bottom - 7 - h - flick),
                                                    (r.centerx + w, r.bottom - 7)])

    def _draw_flag(self, screen, m, cam, cy, t):
        """La sortie : un portail de lumière."""
        x, y = m.flag_x - cam + 20, GROUND_Y - cy
        if not -80 < x < WIDTH + 80:
            return
        for i, color in enumerate(((90, 60, 160), (150, 120, 220), (230, 220, 255))):
            w = 70 - i * 18 + math.sin(t * 0.1 + i) * 4
            pygame.draw.ellipse(screen, color, (x - w / 2, y - 130 + i * 14, w, 130 - i * 22))
        label = self.small.render("SORTIE", True, (255, 255, 255))
        screen.blit(label, label.get_rect(center=(x, y - 145)))

    # ---------- monstres ----------
    def draw_monster(self, screen, mo, cam, cy, t):
        """Dessine les monstres des catacombes ; False si ce n'en est pas un."""
        r = mo.rect.move(-cam, -cy)
        if mo.SPRITE == "ghoul":
            pygame.draw.ellipse(screen, mo.color, (r.x + 4, r.y + 8, r.w - 8, r.h - 14))
            pygame.draw.circle(screen, (150, 170, 150), (r.centerx + mo.facing * 4, r.y + 9), 11)
            for dy in (16, 23):
                pygame.draw.line(screen, (150, 170, 150), (r.centerx, r.y + dy),
                                 (r.centerx + mo.facing * 24, r.y + dy + 5), 4)
            step = math.sin(t * 0.2 + mo.rect.x * 0.1) * 5
            for side in (-1, 1):
                pygame.draw.line(screen, (80, 96, 90), (r.centerx + side * 5, r.bottom - 9),
                                 (r.centerx + side * 7 + step * side, r.bottom), 5)
        elif mo.SPRITE == "spider":
            anchor = (mo.anchor if mo.anchor is not None else mo.rect.y) - cy
            pygame.draw.line(screen, (200, 200, 215), (r.centerx, anchor), r.center, 1)
            for side in (-1, 1):
                for i in range(4):
                    knee = (r.centerx + side * 17, r.y + 2 + i * 6 + math.sin(t * 0.2 + i) * 2)
                    pygame.draw.line(screen, (110, 70, 120), r.center, knee, 3)
                    pygame.draw.line(screen, (110, 70, 120), knee,
                                     (knee[0] + side * 5, knee[1] + 11), 2)
            pygame.draw.circle(screen, mo.color, r.center, 11)
            pygame.draw.polygon(screen, (220, 40, 60), [(r.centerx - 4, r.centery - 9),
                                                        (r.centerx + 4, r.centery - 9),
                                                        (r.centerx, r.centery - 2)])
        elif mo.SPRITE == "wraith":
            bob = math.sin(t * 0.08 + mo.rect.x * 0.05) * 4
            ghost = pygame.Surface((44, 56), pygame.SRCALPHA)
            pygame.draw.circle(ghost, (*mo.color, 170), (22, 18), 16)
            pts = [(6, 18), (38, 18), (40, 50)]
            pts += [(40 - i * 6, 42 + (i % 2) * 10 + math.sin(t * 0.2 + i) * 2) for i in range(1, 6)]
            pygame.draw.polygon(ghost, (*mo.color, 140), pts + [(4, 50)])
            pygame.draw.ellipse(ghost, (10, 10, 25, 230), (16, 26, 12, 14))
            screen.blit(ghost, (r.centerx - 22, r.y - 8 + bob))
        else:
            return False
        ratio = max(0.0, mo.hp) / mo.max_hp
        pygame.draw.rect(screen, (90, 20, 30), (r.x, r.y - 10, r.w, 3))
        pygame.draw.rect(screen, (90, 230, 120), (r.x, r.y - 10, r.w * ratio, 3))
        return True

    def draw_eyes(self, screen, m, cam, cy):
        """Les yeux des monstres brillent par-dessus l'obscurité."""
        for mo in m.monsters:
            r = mo.rect.move(-cam, -cy)
            if not -40 < r.x < WIDTH + 40 or not -40 < r.y < HEIGHT + 40:
                continue
            color = {"wraith": (150, 255, 230), "spider": (255, 60, 70)}.get(mo.SPRITE, (255, 190, 40))
            y = r.centery if mo.SPRITE == "spider" else r.y + 10
            for dx in (-4, 4):
                pygame.draw.circle(screen, color, (r.centerx + dx + mo.facing * 2, y), 2)

    # ---------- obscurité et brume ----------
    def _cut(self, x, y, radius):
        if -radius < x < WIDTH + radius and -radius < y < HEIGHT + radius:
            self.veil.blit(self.lights[radius], (x - radius, y - radius),
                           special_flags=pygame.BLEND_RGBA_SUB)

    def _halo(self, screen, name, x, y):
        img = self.glows[name]
        r = img.get_width() // 2
        if -r < x < WIDTH + r and -r < y < HEIGHT + r:
            screen.blit(img, (x - r, y - r))

    def draw_darkness(self, screen, m, cam, cy, t):
        ground = GROUND_Y - cy
        mist_x = -(int(cam * 1.1 + t * 0.5) % WIDTH)
        for x in (mist_x, mist_x + WIDTH):
            screen.blit(self.mist, (x, ground - 55))

        # halos colorés
        flicker = int(math.sin(t * 0.25) * 3)
        for fire in m.campfires:
            if fire.lit:
                self._halo(screen, "fire", fire.rect.centerx - cam, fire.rect.centery - cy + flicker)
        crystals = []
        first_row = max(0, (cy - GROUND_Y) // TILE)
        for row in range(first_row, min(m.terrain.rows, first_row + HEIGHT // TILE + 2)):
            for col in range(cam // TILE, min(m.terrain.cols, (cam + WIDTH) // TILE + 1)):
                if m.terrain.cells[row][col] == CRYSTAL:
                    crystals.append((col * TILE + 20 - cam, GROUND_Y + row * TILE + 22 - cy))
        shards = [(rw.rect.centerx - cam, rw.rect.centery - cy)
                  for rw in m.rewards if rw.LABEL == "L"]
        for pos in crystals:
            self._halo(screen, "crystal", *pos)
        for pos in shards:
            self._halo(screen, "shard", *pos)

        # voile noir : léger dans le ciel, épais sous terre
        self.veil.fill((3, 0, 10, 105))
        top = max(0, ground + 10)
        if top < HEIGHT:
            self.veil.fill((3, 0, 10, 232), pygame.Rect(0, top + 50, WIDTH, HEIGHT))
            for i in range(5):                                    # transition douce
                self.veil.fill((3, 0, 10, 105 + i * 25), pygame.Rect(0, top + i * 10, WIDTH, 10))

        p = m.player
        self._cut(p.rect.centerx - cam, p.rect.centery - cy, 175)       # lanterne
        for clone in m.squad.clones():
            self._cut(clone.rect.centerx - cam, clone.rect.centery - cy, 70)
        for fire in m.campfires:
            if fire.lit:
                self._cut(fire.rect.centerx - cam, fire.rect.centery - cy, 110)
        for pos in crystals:
            self._cut(*pos, 45)
        for pos in shards:
            self._cut(*pos, 70)
        for rw in m.rewards:
            self._cut(rw.rect.centerx - cam, rw.rect.centery - cy, 45)
        for b in m.bullets:
            self._cut(int(b.x) - cam, int(b.y) - cy, 45)
        self._cut(m.flag_x + 20 - cam, GROUND_Y - 60 - cy, 110)
        for mo in m.monsters:
            if mo.SPRITE == "wraith":
                self._halo(screen, "wraith", mo.rect.centerx - cam, mo.rect.centery - cy)
        screen.blit(self.veil, (0, 0))


# ============================================================
#  Vue principale
# ============================================================
class GameView:
    def __init__(self, screen, model):
        self.screen, self.model = screen, model
        self.font = pygame.font.SysFont(None, 28)
        self.small = pygame.font.SysFont(None, 22)
        self.big = pygame.font.SysFont(None, 56)
        self.huge = pygame.font.SysFont(None, 76)
        self.t = 0
        self.cy = 0                          # caméra verticale (niveau 4)
        self.cavern = None                   # décor des catacombes (créé au besoin)
        self.backgrounds, self.prepared = {}, None
        self.decor, self.plat_cache, self.ground_tiles = [], {}, {}

        # Images de la poupée (marche à 4 phases + saut), retournées pour la gauche
        phases = [0, math.pi / 2, math.pi, 3 * math.pi / 2]
        self.walk = [build_doll(p) for p in phases]
        self.idle, self.jump = build_doll(0.3), build_doll(0, airborne=True)
        self.custom = self._load_custom()        # assets/player.png (facultatif)
        self.dolls = {}                          # TP6 : poupées par palette de thème

        self.shadow = pygame.Surface((80, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 90), (0, 0, 80, 14))

    def _load_custom(self):
        """Si tu ajoutes ta propre image assets/player.png, elle remplace la poupée."""
        path = Path(__file__).parent / "assets" / "player.png"
        if not path.exists():
            return None
        try:
            img = pygame.image.load(str(path)).convert_alpha()
            h = 76
            return pygame.transform.smoothscale(img, (int(img.get_width() * h / img.get_height()), h))
        except pygame.error:
            return None

    # ---------- préparation d'un niveau ----------
    def _prepare(self, theme_name, level_index, length):
        if theme_name not in self.backgrounds:
            self.backgrounds[theme_name] = Background(theme_name)
        self.bg = self.backgrounds[theme_name]
        th = self.th = THEMES[theme_name]
        if theme_name not in self.ground_tiles:
            self.ground_tiles[theme_name] = self._make_ground_tile(th)
        rng = random.Random(level_index + 100)
        self.decor, x = [], 150
        while x < length:
            self.decor.append((x, rng.choice(["flower", "tuft", "tuft", "mushroom", "rock"]),
                               rng.choice([(255, 120, 150), (255, 230, 90), (255, 255, 255),
                                           (150, 170, 255)])))
            x += rng.randint(70, 190)
        self.prepared = (theme_name, level_index)

    def _make_ground_tile(self, th):
        h = HEIGHT - GROUND_Y + 8
        t = pygame.Surface((128, h), pygame.SRCALPHA)
        for y in range(8, h):                                    # terre dégradée
            pygame.draw.line(t, _lerp(th["dirt"], th["dirt_dark"], (y - 8) / h), (0, y), (128, y))
        rng = random.Random(5)
        for _ in range(16):                                      # cailloux
            r = rng.randint(2, 5)
            pygame.draw.ellipse(t, rng.choice([th["dirt_dark"], _lerp(th["dirt"], BLANC, 0.18)]),
                                (rng.randint(0, 120), rng.randint(30, h - 8), r * 2, r))
        pygame.draw.rect(t, th["grass"], (0, 8, 128, 14))
        pygame.draw.rect(t, th["grass_dark"], (0, 20, 128, 4))
        for bx in range(0, 128, 8):                              # brins d'herbe
            pygame.draw.polygon(t, th["grass"], [(bx, 9), (bx + 4, rng.randint(0, 5)), (bx + 8, 9)])
        return t

    def _platform_image(self, w):
        key = (self.prepared[0], w)
        if key not in self.plat_cache:
            th = self.th
            s = pygame.Surface((w, 30), pygame.SRCALPHA)
            pygame.draw.rect(s, CONTOUR, (0, 6, w, 24), border_radius=5)
            pygame.draw.rect(s, th["dirt"], (2, 8, w - 4, 20), border_radius=4)
            for bx in range(0, w, 26):                           # briques
                pygame.draw.line(s, th["dirt_dark"], (bx, 14), (bx, 27), 2)
            pygame.draw.line(s, th["dirt_dark"], (2, 20), (w - 2, 20), 2)
            pygame.draw.rect(s, th["grass"], (0, 4, w, 9), border_radius=4)
            pygame.draw.rect(s, th["grass_dark"], (2, 11, w - 4, 3))
            for bx in range(4, w - 6, 9):
                pygame.draw.polygon(s, th["grass"], [(bx, 6), (bx + 4, 0), (bx + 8, 6)])
            self.plat_cache[key] = s
        return self.plat_cache[key]

    # ---------- outils texte ----------
    def _text(self, text, pos, color=BLANC, font=None):
        font = font or self.font
        self.screen.blit(font.render(text, True, (0, 0, 0)), (pos[0] + 1, pos[1] + 1))
        self.screen.blit(font.render(text, True, color), pos)

    def _centered(self, text, y, color=BLANC, font=None):
        font = font or self.font
        surf = font.render(text, True, color)
        x = WIDTH // 2 - surf.get_width() // 2
        self.screen.blit(font.render(text, True, (0, 0, 0)), (x + 2, y + 2))
        self.screen.blit(surf, (x, y))

    # ---------- éléments du monde ----------
    def _draw_ground(self, cam, limit=None):
        tile = self.ground_tiles[self.prepared[0]]
        for x in range((int(cam) // 128) * 128, int(cam) + WIDTH + 128, 128):
            if limit is None or x < limit:
                self.screen.blit(tile, (x - int(cam), GROUND_Y - 8))

    def _draw_decor(self, cam):
        s, gy = self.screen, GROUND_Y
        for x, kind, color in self.decor:
            sx = x - cam
            if not -30 < sx < WIDTH + 30:
                continue
            if kind == "flower":
                pygame.draw.line(s, self.th["grass_dark"], (sx, gy), (sx, gy - 13), 2)
                pygame.draw.circle(s, color, (sx, gy - 15), 4)
                pygame.draw.circle(s, JAUNE, (sx, gy - 15), 1)
            elif kind == "tuft":
                for dx in (-4, 0, 4):
                    pygame.draw.line(s, self.th["grass"], (sx + dx, gy), (sx + dx * 2, gy - 11), 2)
            elif kind == "mushroom":
                cap = (255, 90, 90) if self.th["body"] == "sun" else (110, 230, 255)
                pygame.draw.rect(s, (240, 230, 210), (sx - 2, gy - 8, 5, 8))
                pygame.draw.ellipse(s, cap, (sx - 8, gy - 17, 16, 11))
                pygame.draw.circle(s, BLANC, (sx - 3, gy - 13), 2)
                pygame.draw.circle(s, BLANC, (sx + 3, gy - 12), 1)
            else:
                pygame.draw.ellipse(s, (110, 110, 125), (sx - 9, gy - 9, 18, 11))
                pygame.draw.ellipse(s, (150, 150, 165), (sx - 6, gy - 9, 10, 5))
        m = self.model                                           # panneaux de distance
        for x in range(1000, int(m.length) - 300, 1000):
            sx = x - cam
            if -40 < sx < WIDTH + 40:
                pygame.draw.rect(s, (92, 58, 36), (sx - 3, gy - 46, 6, 46))
                pygame.draw.rect(s, (170, 118, 70), (sx - 30, gy - 62, 60, 24), border_radius=4)
                pygame.draw.rect(s, (92, 58, 36), (sx - 30, gy - 62, 60, 24), 2, border_radius=4)
                label = self.small.render(f"{x // 100} m", True, (60, 36, 20))
                s.blit(label, label.get_rect(center=(sx, gy - 50)))

    def _draw_flag(self, cam):
        sx, gy, t = self.model.flag_x - cam, GROUND_Y - self.cy, self.t
        if not -60 < sx < WIDTH + 60:
            return
        s = self.screen
        pygame.draw.ellipse(s, (100, 100, 110), (sx - 18, gy - 10, 36, 14))
        pygame.draw.rect(s, (225, 225, 235), (sx - 3, gy - 220, 6, 214))
        pygame.draw.rect(s, CONTOUR, (sx - 3, gy - 220, 6, 214), 1)
        pygame.draw.circle(s, JAUNE, (sx, gy - 224), 6)
        top, bottom = [], []
        for i in range(7):
            wave = math.sin(t * 0.1 + i * 0.8) * 4
            top.append((sx + 3 + i * 8, gy - 212 + wave))
            bottom.append((sx + 3 + i * 8, gy - 176 + wave - i * 3))
        pygame.draw.polygon(s, ROSE, top + bottom[::-1])
        pygame.draw.polygon(s, CONTOUR, top + bottom[::-1], 2)
        label = self.small.render("ARRIVÉE", True, BLANC)
        s.blit(label, label.get_rect(center=(sx, gy - 240)))

    def _draw_monster(self, m, cam):
        r, color, f = m.rect.move(-cam, -self.cy), m.color, m.facing
        tint = self.model.themes.monster_look.tint          # TP6 : thème
        if tint:
            color = _lerp(color, tint, 0.4)
        if self.cy == 0 and self.model.terrain is None:
            shadow = pygame.transform.scale(self.shadow, (int(r.w * 1.1), 10))
            self.screen.blit(shadow, (r.centerx - shadow.get_width() // 2, GROUND_Y - 4))
        if m.FLYING:                                            # ailes qui battent
            flap = int(math.sin(self.t * 0.4) * 5)
            wing = pygame.Rect(0, 0, r.w // 2, r.h // 3)
            wing.midright = (r.x + 2, r.y + r.h // 3 - flap)
            pygame.draw.ellipse(self.screen, BLANC, wing)
            wing.midleft = (r.right - 2, r.y + r.h // 3 - flap)
            pygame.draw.ellipse(self.screen, BLANC, wing)
        body = pygame.Rect(r.x, r.y, r.w, int(r.h * 0.8))
        pygame.draw.rect(self.screen, color, body,
                         border_radius=4 if m.SPRITE == "robot" else r.w // 3)
        self._draw_sprite_extras(m, r, f)
        foot_w, foot_y = max(4, r.w // 4), r.y + int(r.h * 0.7)
        for i in range(3):
            pygame.draw.rect(self.screen, color,
                             (r.x + i * (r.w - foot_w) // 2, foot_y, foot_w, r.h - int(r.h * 0.7)))
        eye_y, eye_r = r.y + r.h // 3, max(3, r.w // 6)
        for ex in (r.x + r.w // 3, r.x + 2 * r.w // 3):
            pygame.draw.circle(self.screen, BLANC, (ex, eye_y), eye_r)
            pygame.draw.circle(self.screen, NOIR, (ex + f * (eye_r // 3), eye_y), max(1, eye_r // 2))
        if m.shield_up:
            pygame.draw.circle(self.screen, CYAN, r.center, r.w // 2 + 6, 3)
        ratio = max(0.0, m.hp) / m.max_hp                       # barre de vie
        pygame.draw.rect(self.screen, ROUGE, (r.x, r.y - 8, r.width, 4))
        pygame.draw.rect(self.screen, VERT, (r.x, r.y - 8, r.width * ratio, 4))

    def _draw_sprite_extras(self, m, r, f):
        """Détails propres aux monstres du TP5 (zombie, dragon, robot)."""
        s = self.screen
        if m.SPRITE == "zombie":                       # bras tendus + cicatrice
            for dy in (0.35, 0.5):
                y = int(r.y + r.h * dy)
                pygame.draw.line(s, (90, 125, 70), (r.centerx, y),
                                 (r.centerx + f * int(r.w * 0.85), y - 4), 5)
            pygame.draw.line(s, (60, 85, 50), (r.x + 6, r.y + int(r.h * 0.55)),
                             (r.right - 6, r.y + int(r.h * 0.65)), 2)
        elif m.SPRITE == "dragon":                     # cornes + flamme
            for hx in (r.x + 6, r.right - 6):
                pygame.draw.polygon(s, BLANC, [(hx - 4, r.y + 4), (hx + 4, r.y + 4),
                                               (hx, r.y - 9)])
            mx, my = r.centerx + f * (r.w // 2), r.y + r.h // 2
            pygame.draw.polygon(s, ORANGE, [(mx, my - 4), (mx + f * 14, my), (mx, my + 4)])
        elif m.SPRITE == "robot":                      # antenne + visière
            pygame.draw.line(s, GRIS, (r.centerx, r.y), (r.centerx, r.y - 10), 2)
            pygame.draw.circle(s, ROUGE, (r.centerx, r.y - 11), 3)
            pygame.draw.rect(s, (30, 40, 60), (r.x + 4, r.y + r.h // 3 - 6, r.w - 8, 12),
                             border_radius=3)

    def _draw_reward(self, rw, cam):
        if rw.timer < 120 and (rw.timer // 8) % 2 == 0:
            return
        bob = math.sin(self.t * 0.08 + rw.rect.x) * 3          # flotte doucement
        c = (rw.rect.centerx - cam, rw.rect.centery + bob - self.cy)
        h, shape = rw.SIZE // 2, self.model.themes.reward_look.shape
        if shape == "diamond":                                  # TP6 : thème
            pts = [(c[0], c[1] - h - 3), (c[0] + h + 3, c[1]), (c[0], c[1] + h + 3), (c[0] - h - 3, c[1])]
            pygame.draw.polygon(self.screen, rw.COLOR, pts)
            pygame.draw.polygon(self.screen, BLANC, pts, 2)
        elif shape == "square":
            box = pygame.Rect(0, 0, rw.SIZE, rw.SIZE)
            box.center = (int(c[0]), int(c[1]))
            pygame.draw.rect(self.screen, rw.COLOR, box, border_radius=4)
            pygame.draw.rect(self.screen, BLANC, box, 2, border_radius=4)
        else:
            pygame.draw.circle(self.screen, rw.COLOR, c, h)
            pygame.draw.circle(self.screen, BLANC, c, h, 2)
        label = self.small.render(rw.LABEL, True, NOIR)
        self.screen.blit(label, label.get_rect(center=c))

    def _doll_set(self):
        """Poupées (marche, repos, saut) aux couleurs du thème courant."""
        palette = self.model.themes.player_look.palette
        if palette not in self.dolls:
            phases = [0, math.pi / 2, math.pi, 3 * math.pi / 2]
            self.dolls[palette] = ([build_doll(ph, False, *palette) for ph in phases],
                                   build_doll(0.3, False, *palette),
                                   build_doll(0, True, *palette))
        return self.dolls[palette]

    def _doll_image(self, p):
        if self.custom:
            return self.custom
        walk, idle, jump = self._doll_set()
        if not p.on_ground:
            return jump
        if p.moving:
            return walk[int(p.walk_phase * 1.2) % 4]
        return idle

    def _draw_abilities(self, p, r, ability):
        """Auras des pouvoirs temporaires (Decorator)."""
        s = self.screen
        if ability.is_invincible():                            # halo doré qui pulse
            rad = 38 + int(math.sin(self.t * 0.2) * 3)
            glow = pygame.Surface((100, 100), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 215, 0, 70), (50, 50), rad)
            s.blit(glow, (r.centerx - 50, r.centery - 50))
            pygame.draw.circle(s, (255, 215, 0), r.center, rad, 3)
        if ability.speed_multiplier() > 1:                     # traînées de vitesse
            for i in range(3):
                y = r.y + 12 + i * 14
                x = r.centerx - p.facing * 20
                pygame.draw.line(s, (120, 255, 150), (x, y), (x - p.facing * (18 + i * 4), y), 3)
        if ability.damage_multiplier() > 1:                    # anneau rouge d'attaque
            pygame.draw.circle(s, (255, 90, 90), r.center, 30 + int(math.sin(self.t * 0.3) * 2), 2)

    def _draw_player(self, p, cam, ghost=False):
        r = p.rect.move(-cam, -self.cy)
        if self.model.terrain is None:
            shadow = pygame.transform.scale(self.shadow, (40, 10))
            self.screen.blit(shadow, (r.centerx - 20, GROUND_Y - 4))
        self._draw_abilities(p, r, self.model.player.ability)
        if p.shielded and not self.model.player.ability.is_invincible():
            pygame.draw.circle(self.screen, CYAN, (r.centerx, r.centery), 38, 3)
        if p.invincible > 0 and (p.invincible // 5) % 2 == 0:
            return
        img = self._doll_image(p)
        if p.facing < 0:
            img = pygame.transform.flip(img, True, False)
        if ghost:                                              # copie : semi-transparente
            img = img.copy()
            img.set_alpha(150)
        self.screen.blit(img, (r.centerx - img.get_width() // 2, r.bottom - img.get_height() + 3))
        # Arme tenue dans la main
        w, f = p.weapon, p.facing
        hand = (r.centerx + f * 17, r.y + 27)
        gun = pygame.Rect(hand[0] if f > 0 else hand[0] - 13, hand[1] - 3, 13, 6)
        pygame.draw.rect(self.screen, CONTOUR, gun.inflate(2, 2), border_radius=2)
        pygame.draw.rect(self.screen, w.color, gun, border_radius=2)
        if p.cooldown >= w.cooldown - 3 and w.cooldown:        # éclair au tir
            pygame.draw.circle(self.screen, (255, 255, 200), (hand[0] + f * 16, hand[1]), 5)

    def _draw_hud(self):
        m, p = self.model, self.model.player
        self._text(f"Score : {p.score}", (10, 10))
        self._text(f"Niveau {m.level_index + 1}/{len(m.levels)} - {m.config.name} ({m.world.NAME})", (10, 36))
        self._text(f"Monstres vaincus : {m.kills}", (10, 62), VERT, self.small)
        ratio = max(0.0, p.health) / p.MAX_HEALTH               # barre de santé
        color = VERT if ratio > 0.5 else ORANGE if ratio > 0.25 else ROUGE
        pygame.draw.rect(self.screen, (0, 0, 0), (9, 86, 164, 20), border_radius=5)
        pygame.draw.rect(self.screen, color, (11, 88, int(160 * ratio), 16), border_radius=4)
        self._text(f"{int(p.health)} PV", (180, 88), color, self.small)
        self._text(f"Record : {m.high_score}", (WIDTH - 150, 10))
        self._text(f"Thème : {m.themes.label}", (WIDTH - 260, 36), BLANC, self.small)
        y = 58                                                   # pouvoirs (Decorator)
        for name, frames in p.ability.active():
            self._text(f"{name} {frames // 60 + 1} s", (WIDTH - 150, y), JAUNE, self.small)
            y += 20
        if m.squad.copies_seconds:                               # copies (Composite)
            n = len(m.squad.clones())
            self._text(f"Copies x{n} {m.squad.copies_seconds + 1} s", (WIDTH - 150, y),
                       ROSE, self.small)

        # Barre de progression du niveau (poupée -> drapeau)
        bx, bw = 270, 260
        pygame.draw.rect(self.screen, (0, 0, 0), (bx - 2, 18, bw + 4, 12), border_radius=6)
        pygame.draw.rect(self.screen, (70, 70, 90), (bx, 20, bw, 8), border_radius=4)
        done = max(0.0, min(1.0, p.rect.centerx / m.flag_x))
        pygame.draw.rect(self.screen, ROSE, (bx, 20, int(bw * done), 8), border_radius=4)
        pygame.draw.circle(self.screen, BLANC, (bx + int(bw * done), 24), 7)
        pygame.draw.polygon(self.screen, JAUNE, [(bx + bw + 4, 14), (bx + bw + 4, 28), (bx + bw + 18, 21)])

        if m.shards_needed:                                      # niveau 4
            self._text(f"Fragments de lune : {p.shards}/{m.shards_needed}", (10, 112),
                       (190, 230, 255))
            self._text("S : creuser en bas  |  E : creuser devant  |  R : feu de camp",
                       (10, HEIGHT - 52), BLANC, self.small)
        x = 10                                                   # armes (touches 1, 2, 3)
        for i, w in enumerate(p.weapons):
            label = f"{i + 1}:{w.name}"
            self._text(label, (x, HEIGHT - 28), w.color if i == p.weapon_index else GRIS)
            x += self.font.size(label)[0] + 18
        y = HEIGHT - 28                                          # effets temporaires
        for name, frames in p.effects.items():
            self._text(f"{'Vitesse' if name == 'speed' else 'Bouclier'} {frames / 60:.0f}s",
                       (WIDTH - 130, y), VERT if name == "speed" else CYAN, self.small)
            y -= 22

    # ---------- écrans ----------
    def draw_scene(self):
        m, cam = self.model, int(self.model.camera_x)
        if m.terrain is not None:
            self._draw_cavern_scene(cam)
            return
        self.cy = 0
        if self.prepared != (m.background_theme, m.level_index):
            self._prepare(m.background_theme, m.level_index, m.length)
        self.t += 1
        self.bg.draw(self.screen, cam, self.t)
        self._draw_ground(cam, m.length)
        self._draw_decor(cam)
        self._draw_flag(cam)
        for plat in m.platforms[1:]:
            if plat.right > cam and plat.left < cam + WIDTH:
                self.screen.blit(self._platform_image(plat.w), (plat.x - cam, plat.y - 4))
        for rw in m.rewards:
            self._draw_reward(rw, cam)
        for mo in m.monsters:
            if cam - 120 < mo.rect.x < cam + WIDTH + 120:
                self._draw_monster(mo, cam)
        self._draw_actors(cam)
        self._draw_hud()

    def _draw_actors(self, cam):
        """Joueur, copies, tirs et textes flottants."""
        m = self.model
        for clone in m.squad.clones():                           # copies (Composite)
            self._draw_player(clone, cam, ghost=True)
        self._draw_player(m.player, cam)
        theme_bullet = m.themes.bullet_look.color                # thème : couleur des tirs
        for b in m.bullets + m.enemy_bullets:
            c = (int(b.x - cam), int(b.y - self.cy))
            color = theme_bullet if (theme_bullet and b in m.bullets) else b.color
            pygame.draw.circle(self.screen, color, c, 5)
            pygame.draw.circle(self.screen, BLANC, c, 2)
        for text, x, y, color, _ in m.messages:
            self._text(text, (x - cam, y - self.cy), color, self.small)

    def _draw_cavern_scene(self, cam):
        m = self.model
        if self.cavern is None:
            self.cavern = CavernRenderer()
        self.t += 1
        self.cy = int(m.camera_y)
        self.cavern.draw_world(self.screen, m, cam, self.cy, self.t)
        self._draw_flag(cam)
        for rw in m.rewards:
            self._draw_reward(rw, cam)
        for mo in m.monsters:
            if cam - 120 < mo.rect.x < cam + WIDTH + 120:
                if not self.cavern.draw_monster(self.screen, mo, cam, self.cy, self.t):
                    self._draw_monster(mo, cam)
        self._draw_actors(cam)
        self.cavern.draw_darkness(self.screen, m, cam, self.cy, self.t)
        self.cavern.draw_eyes(self.screen, m, cam, self.cy)
        self._draw_hud()

    def draw_tutorial(self, run):
        """TP7 : panneau du tutoriel (DÉMO / À TOI / INFO) lu dans le scénario."""
        step = run.shown
        if step is None:
            return
        colors = {"DÉMO": CYAN, "À TOI": JAUNE, "INFO": BLANC}
        color = colors.get(step.LABEL, BLANC)
        w, h = 600, 64 + 24 * len(step.lines)
        x, y = (WIDTH - w) // 2, 122
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 175))
        self.screen.blit(panel, (x, y))
        pygame.draw.rect(self.screen, color, (x, y, w, h), 2, border_radius=6)
        n, total = run.progress
        self._text(f"{step.LABEL}   {n}/{total}", (x + 12, y + 8), color, self.small)
        for i, line in enumerate(step.lines):
            self._text(line, (x + 12, y + 30 + i * 24), color if i == 0 else BLANC,
                       self.font if i == 0 else self.small)
        hint = "ENTRÉE : étape suivante   |   Échap : quitter"
        self._text(hint, (x + 12, y + h - 22), GRIS, self.small)

    def draw_banner(self, title, lines=(), color=BLANC):
        panel = pygame.Surface((WIDTH, 170), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 170))
        self.screen.blit(panel, (0, HEIGHT // 2 - 105))
        self._centered(title, 220, color, self.big)
        for i, line in enumerate(lines):
            self._centered(line, 285 + i * 30, color)

    def draw_theme_menu(self, names, index):
        """TP6 : écran de choix du thème avant de commencer (aperçu en direct)."""
        m = self.model
        self.t += 1
        cam = self.t * 1.6
        bg = m.themes.background_look.name or "sunset"
        if self.prepared is None or self.prepared[0] != bg or self.prepared[1] != 0:
            self._prepare(bg, 0, 10 ** 7)
        self.bg.draw(self.screen, cam, self.t)
        self._draw_ground(cam)
        self._draw_decor(cam)
        walk = self._doll_set()[0]                       # poupée aux couleurs du thème
        self.screen.blit(pygame.transform.scale(self.shadow, (40, 10)), (WIDTH // 2 - 20, GROUND_Y - 4))
        self.screen.blit(walk[(self.t // 6) % 4], (WIDTH // 2 - 30, GROUND_Y - 73))
        self._centered("CHOISIS TON THÈME", 40, ROSE, self.huge)
        panel = pygame.Surface((420, 5 * 44 + 20), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 120))
        self.screen.blit(panel, (WIDTH // 2 - 210, 104))
        for i, name in enumerate(names):
            sel = i == index
            label = THEME_STYLES[name].label
            self._centered(f"> {label} <" if sel else label, 128 + i * 44,
                           JAUNE if sel else BLANC, self.big if sel else self.font)
        # aperçu : monstre, tir et reward aux couleurs du thème
        look = m.themes
        y = 372
        tint = look.monster_look.tint
        mc = _lerp(NormalMonster.COLOR, tint, 0.4) if tint else NormalMonster.COLOR
        pygame.draw.circle(self.screen, mc, (WIDTH // 2 - 90, y), 14)
        pygame.draw.circle(self.screen, look.bullet_look.color or JAUNE, (WIDTH // 2, y), 6)
        h, c = 12, (WIDTH // 2 + 90, y)
        if look.reward_look.shape == "diamond":
            pts = [(c[0], c[1] - h), (c[0] + h, c[1]), (c[0], c[1] + h), (c[0] - h, c[1])]
            pygame.draw.polygon(self.screen, JAUNE, pts)
        elif look.reward_look.shape == "square":
            pygame.draw.rect(self.screen, JAUNE, (c[0] - h, c[1] - h, 2 * h, 2 * h), border_radius=4)
        else:
            pygame.draw.circle(self.screen, JAUNE, c, h)
        for dx, txt in ((-90, "Monstre"), (0, "Tir"), (90, "Reward")):
            surf = self.small.render(txt, True, BLANC)
            self.screen.blit(surf, (WIDTH // 2 + dx - surf.get_width() // 2, y + 24))
        self._centered(f"Haut / Bas : choisir  |  ENTRÉE : commencer  |  1-{len(m.levels)} : niveau  |  Échap : retour",
                       HEIGHT - 40, BLANC, self.small)

    def draw_menu(self, items, index):
        """Menu animé : la poupée marche dans le décor qui défile."""
        self.t += 1
        cam = self.t * 1.6
        if self.prepared is None or self.prepared[0] != "sunset":
            self._prepare("sunset", 0, 10 ** 7)
        self.bg.draw(self.screen, cam, self.t)
        self._draw_ground(cam)
        self._draw_decor(cam)
        img = self.walk[(self.t // 6) % 4]
        self.screen.blit(pygame.transform.scale(self.shadow, (40, 10)), (WIDTH // 2 - 20, GROUND_Y - 4))
        self.screen.blit(img, (WIDTH // 2 - 30, GROUND_Y - 73))
        self._centered("LILA ET LES CAUCHEMARS", 55, ROSE, self.huge)
        self._centered("Protège le sommeil de l'enfant jusqu'au lever du jour !", 125, BLANC)
        for i, item in enumerate(items):
            sel = i == index
            self._centered(f"> {item} <" if sel else item, 190 + i * 48,
                           JAUNE if sel else BLANC, self.big if sel else self.font)
        self._centered(f"Record : {self.model.high_score}", 345, BLANC, self.small)
        for i, line in enumerate([
                "Q D ou flèches : avancer / reculer   |   Z ou flèche haut : sauter   |   ESPACE ou clic : tirer",
                "Saute sur la tête des monstres pour les écraser   |   1 2 3 : changer d'arme",
                "P / Échap : pause   |   Bonus : I invincible (10 s)  H vitesse  F attaque  D copies"]):
            self._centered(line, HEIGHT - 78 + i * 22, BLANC, self.small)