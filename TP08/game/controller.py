"""CONTRÔLEUR : lit clavier/souris, envoie des commandes au modèle,
gère les états du jeu et fait tourner la boucle principale.

Lancer le jeu :  python controller.py   (ou python main.py)
"""
import pygame

from audio import AudioManager
from model import HEIGHT, WIDTH, GameModel, ThemeFacade
from tutorial import Controls, Scenario, TutorialRunner
from view import GameView

FPS = 60
THEME_MUSIC = {
    "sunset": "music_classic",
    "night": "music_fantasy",
    "space": "music_space",
    "abyss": "music_abyss",
}
# États : "menu", "theme_select", "playing", "paused", "level_complete", "game_over", "victory",
#          "tutorial", "tutorial_end"  (TP7)


class GameController:
    MENU_ITEMS = ["Jouer", "Tutoriel", "Quitter"]

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Lila et les cauchemars - MVC")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.model = GameModel()
        self.view = GameView(self.screen, self.model)
        self.audio = AudioManager()
        self.audio.play_music("music_menu")
        self.state = "menu"
        self.menu_index = 0
        self.theme_index = 0
        self.running = True
        # TP7 : le scénario du tutoriel est lu dans un fichier dès le démarrage du jeu
        try:
            self.scenario = Scenario.load()
        except ValueError as err:                 # fichier absent ou mal écrit : le jeu continue
            print("Tutoriel indisponible :", err)
            self.scenario = None
        self.tutorial = None

    def _play_level_music(self):
        # TP6 : la musique du thème choisi (Façade), sinon celle du monde.
        # Les catacombes gardent toujours leur musique.
        theme = self.model.config.theme
        name = THEME_MUSIC.get(theme, "music_classic")
        if theme != "abyss":
            name = self.model.themes.sound_look.music or name
        self.audio.play_music(name)

    def open_theme_select(self):
        self.state = "theme_select"
        self.theme_index = ThemeFacade.ORDER.index(self.model.themes.current)
        self._preview_music()

    def _preview_music(self):
        self.audio.play_music(self.model.themes.sound_look.music or "music_menu")

    # ---------- TP7 : tutoriel interactif ----------
    def start_tutorial(self):
        """Charge le niveau du tutoriel (lu dans un fichier) et lance le scénario."""
        m = self.model
        m.use_levels([m.loader.load(self.scenario.level_file)])
        self.tutorial = TutorialRunner(m, self.scenario)
        self.state = "tutorial"
        self._play_level_music()

    def leave_tutorial(self):
        """Rend au jeu ses vrais niveaux."""
        self.model.use_levels(self.model.campaign)
        self.tutorial = None

    # ---------- événements ----------
    def start_new_game(self, level_index=0):
        self.model.new_game()
        if level_index:                      # accès direct à un niveau (touches 1 à 4)
            self.model.level_index = level_index
            self.model.load_level()
        self.state = "playing"
        self._play_level_music()

    def handle_key(self, key):
        m = self.model
        if self.state == "menu":
            if key == pygame.K_ESCAPE:
                self.running = False
            elif key in (pygame.K_UP, pygame.K_DOWN):
                step = -1 if key == pygame.K_UP else 1
                self.menu_index = (self.menu_index + step) % len(self.MENU_ITEMS)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                item = self.MENU_ITEMS[self.menu_index]
                if item == "Jouer":
                    self.open_theme_select()
                elif item == "Tutoriel":
                    if self.scenario:
                        self.start_tutorial()
                else:
                    self.running = False

        elif self.state == "theme_select":            # TP6 : choix du thème (Façade)
            names = ThemeFacade.ORDER
            if key == pygame.K_ESCAPE:
                self.state = "menu"
                self.audio.play_music("music_menu")
            elif key in (pygame.K_UP, pygame.K_DOWN):
                step = -1 if key == pygame.K_UP else 1
                self.theme_index = (self.theme_index + step) % len(names)
                m.choose_theme(names[self.theme_index])
                self._preview_music()
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_new_game()
            elif pygame.K_1 <= key < pygame.K_1 + len(m.levels):
                self.start_new_game(key - pygame.K_1)

        elif self.state == "tutorial":
            if key == pygame.K_ESCAPE:
                self.leave_tutorial()
                self.state = "menu"
                self.audio.play_music("music_menu")
            elif key == pygame.K_RETURN:
                self.tutorial.skip()                  # étape suivante
            elif pygame.K_1 <= key <= pygame.K_9:
                m.select_weapon(key - pygame.K_1)

        elif self.state == "tutorial_end":
            self.leave_tutorial()
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.open_theme_select()
            elif key in (pygame.K_m, pygame.K_ESCAPE):
                self.state = "menu"
                self.audio.play_music("music_menu")
            else:
                self.start_tutorial()                 # n'importe quelle autre touche : rejouer

        elif self.state == "playing":
            if key in (pygame.K_p, pygame.K_ESCAPE):
                self.state = "paused"
                self.audio.pause_music()
            elif pygame.K_1 <= key <= pygame.K_9:
                m.select_weapon(key - pygame.K_1)
            elif key == pygame.K_n:
                m.spawn_monster()                 # monstre créé à la demande
            elif key == pygame.K_r:
                m.respawn(heal=False)             # niveau 4 : revenir au feu de camp

        elif self.state == "paused":
            if key in (pygame.K_p, pygame.K_ESCAPE):
                self.state = "playing"
                self._play_level_music()
            elif key == pygame.K_m:
                self.state = "menu"
                self.audio.play_music("music_menu")

        elif self.state == "level_complete":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                m.next_level()
                self.state = "playing"
                self._play_level_music()

        elif self.state == "game_over":
            if key == pygame.K_r:
                if not m.respawn():               # niveau 4 : reprendre au feu de camp
                    m.load_level()                # sinon réessayer ce niveau
                self.state = "playing"
                self._play_level_music()
            elif key in (pygame.K_m, pygame.K_ESCAPE):
                self.state = "menu"
                self.audio.play_music("music_menu")

        elif self.state == "victory":
            if key in (pygame.K_RETURN, pygame.K_r):
                self.open_theme_select()
            elif key in (pygame.K_m, pygame.K_ESCAPE):
                self.state = "menu"
                self.audio.play_music("music_menu")

    # ---------- mise à jour ----------
    def _read_controls(self):
        """Lit le clavier et la souris -> (touches, Controls)."""
        m, keys = self.model, pygame.key.get_pressed()
        dx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) \
            - int(keys[pygame.K_LEFT] or keys[pygame.K_q])
        jump = bool(keys[pygame.K_z] or keys[pygame.K_UP] or keys[pygame.K_w])
        fire, target = False, None
        if pygame.mouse.get_pressed()[0]:         # clic : vers la souris
            mx, my = pygame.mouse.get_pos()
            fire, target = True, (mx + m.camera_x, my + m.camera_y)   # écran -> monde
        elif keys[pygame.K_SPACE]:
            fire = True                           # espace : auto-visée
        return keys, Controls(dx, jump, fire, target)

    def update_tutorial(self):
        m = self.model
        _, controls = self._read_controls()
        self.tutorial.update(controls)            # le scénario décide : démo ou joueur
        m.update()
        for name in m.pop_sounds():
            self.audio.play(name)
            self.tutorial.notice(name)
        if self.tutorial.finished or m.level_won:
            self.audio.stop_music()
            self.state = "tutorial_end"

    def update_playing(self):
        m = self.model
        keys, controls = self._read_controls()
        jump = controls.jump
        m.set_input(controls.dx, jump)            # avancer / reculer / sauter
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:       # niveau 4 : creuser
            m.dig("down")
        elif keys[pygame.K_e]:
            m.dig("up" if jump else "front")

        if controls.fire:
            m.fire(controls.target)

        m.update()

        if m.player.is_dead():
            m.record_score()
            self.audio.stop_music()
            self.state = "game_over"
        elif m.level_won:
            m.finish_level()
            self.audio.stop_music()
            self.state = "victory" if m.is_last_level() else "level_complete"

        for name in m.pop_sounds():
            self.audio.play(name)

    # ---------- affichage ----------
    def draw(self):
        v, m = self.view, self.model
        if self.state == "menu":
            v.draw_menu(self.MENU_ITEMS, self.menu_index)
            return
        if self.state == "theme_select":
            v.draw_theme_menu(ThemeFacade.ORDER, self.theme_index)
            return
        v.draw_scene()
        if self.state == "tutorial":
            v.draw_tutorial(self.tutorial)
        elif self.state == "tutorial_end":
            v.draw_banner("TUTORIEL TERMINÉ !", ["Tu sais jouer, Lila !",
                          "ENTRÉE : jouer   |   M : menu   |   autre touche : rejouer"], (40, 200, 90))
        elif self.state == "paused":
            v.draw_banner("PAUSE", ["P / Échap : reprendre", "M : menu"])
        elif self.state == "level_complete":
            v.draw_banner(f"HEURE {m.level_index + 1} SURVÉCUE !",
                          [f"Score : {m.player.score}", "ENTRÉE : heure suivante"],
                          (40, 200, 90))
        elif self.state == "game_over":
            v.draw_banner("LES CAUCHEMARS ONT GAGNÉ",
                          [f"Score : {m.player.score}",
                           "R : reprendre au feu de camp   |   M : menu" if m.can_respawn
                           else "R : réessayer le niveau   |   M : menu"], (230, 50, 50))
        elif self.state == "victory":
            v.draw_banner("LE SOLEIL SE LÈVE !",
                          [f"Score final : {m.player.score}",
                           "ENTRÉE : rejouer   |   M : menu"], (255, 220, 0))

    # ---------- boucle principale ----------
    def step(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.handle_key(event.key)
        if self.state == "playing":
            self.update_playing()
        elif self.state == "tutorial":
            self.update_tutorial()
        self.draw()
        pygame.display.flip()

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.step()
        pygame.quit()


if __name__ == "__main__":
    GameController().run()