"""TP8 - LES ASPECTS DU JEU (AOP) : journal, mesure de performance, surveillance.

Aucun de ces trois aspects n'est écrit dans model.py / controller.py / view.py.
Ils sont tissés autour des méthodes du jeu par aop.Weaver (voir main_aop.py).

  LoggingAspect    -> « Log game events »        journal des événements (fichier + console)
  ProfilingAspect  -> « Measure game performance » temps d'exécution des opérations (Profiling)
  MonitoringAspect -> « Monitor game events »    statistiques + réactions (messages, combos)
  HudAspect        -> petit affichage en jeu des mesures (F1 / F2 / F3)
"""
import json
import logging
import time
from collections import Counter, deque
from pathlib import Path

import pygame

import model
from aop import (Aspect, after, after_returning, around, before)

BASE_DIR = Path(__file__).parent


def _path(name):
    path = Path(name)
    path = path if path.is_absolute() else BASE_DIR / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


# ============================================================
#  1) JOURNAL DES ÉVÈNEMENTS
# ============================================================
class LoggingAspect(Aspect):
    """Écrit chaque opération importante dans logs/game.log (tout) et dans la
    console (seulement l'important : les tirs et les touches restent dans le fichier)."""

    def __init__(self, file="logs/game.log", console=True):
        super().__init__()
        self.log = logging.getLogger(f"lila.events.{id(self)}")
        self.log.setLevel(logging.DEBUG)
        self.log.propagate = False
        fmt = logging.Formatter("%(asctime)s.%(msecs)03d  %(message)s", "%H:%M:%S")
        handlers = [(logging.FileHandler(_path(file), "w", encoding="utf-8"), logging.DEBUG)]
        if console:
            handlers.append((logging.StreamHandler(), logging.INFO))
        for handler, level in handlers:
            handler.setLevel(level)
            handler.setFormatter(fmt)
            self.log.addHandler(handler)

    def event(self, kind, text, level=logging.INFO):
        self.log.log(level, "%-9s %s", kind, text)

    # ---------- démarrage ----------
    @before("GameController.run")
    def game_opened(self, jp):
        self.event("JEU", "Le jeu démarre")

    @after("GameController.run")
    def game_closed(self, jp):
        self.event("JEU", "Le jeu se termine")

    @after_returning("GameModel.new_game")
    def new_game(self, jp):
        self.event("PARTIE", "Nouvelle partie")

    @after_returning("GameModel.load_level")
    def level_loaded(self, jp):
        m = jp.target
        self.event("NIVEAU", f"Niveau {m.level_index + 1} « {m.config.name} » chargé : "
                             f"monde {type(m.config.world).__name__}, {len(m.monsters)} monstres")

    @after_returning("GameModel.finish_level")
    def level_done(self, jp):
        self.event("NIVEAU", f"Niveau {jp.target.level_index + 1} réussi, score {jp.target.player.score}")

    @before("GameController.start_tutorial")
    def tutorial(self, jp):
        self.event("TUTO", "Le tutoriel commence")

    # ---------- tirs et touches ----------
    @after_returning("GameModel.fire")
    def shot(self, jp):
        if jp.result:                                   # fire() renvoie False pendant le délai de recharge
            m = jp.target
            self.event("TIR", f"{m.player.weapon.name} ({len(m.squad.units())} tireur(s))",
                       logging.DEBUG)

    @after_returning("Monster.take_damage")
    def monster_hit(self, jp):
        monster, weapon = jp.target, jp.args[0]
        verb = "ÉCRASÉ" if weapon is model.ECRASEMENT else "TOUCHÉ"
        self.event(verb, f"{type(monster).__name__} par « {weapon.name} » "
                         f"(PV {max(monster.hp, 0):.1f}/{monster.max_hp:.1f})", logging.DEBUG)

    @after("GameModel._kill_monster")
    def monster_killed(self, jp):
        monster = jp.args[0]
        self.event("VICTOIRE", f"{type(monster).__name__} vaincu (+{monster.points} pts, "
                               f"score {jp.target.player.score})")

    @after_returning("GameModel.spawn_monster")
    def monster_spawned(self, jp):
        if jp.result:
            self.event("APPARITION", type(jp.result).__name__)

    # ---------- récompenses et blessures ----------
    @after_returning("Reward.apply")
    def reward_taken(self, jp):
        self.event("RÉCOMPENSE", f"{type(jp.target).__name__} : {jp.result}")

    @around("GameModel._hurt_player")
    def hurt(self, jp, proceed):
        p = jp.target.player
        before_hp = p.health                      # on note la vie avant...
        result = proceed()                        # ... l'appel d'origine a lieu ...
        lost = before_hp - p.health               # ... puis on compare
        if lost > 0:
            self.event("BLESSURE", f"Lila perd {lost:.0f} PV (reste {max(p.health, 0):.0f})")
            if p.is_dead():
                self.event("MORT", f"Lila est vaincue, score {p.score}")
        return result


# ============================================================
#  2) MESURE DES PERFORMANCES (profilage)
# ============================================================
class ProfilingAspect(Aspect):
    """Chronomètre des opérations choisies, sans toucher à leur code (conseil @around)."""
    BUDGET_MS = 1000 / model.FPS                      # une image doit durer moins de 16,7 ms

    def __init__(self, report_file="logs/profile.txt", slow_ms=20.0, max_slow_logs=10):
        super().__init__()
        self.report_file, self.slow_ms = report_file, slow_ms
        self.max_slow_logs, self.slow_count = max_slow_logs, 0
        self.stats = {}                               # nom -> [appels, total, min, max, moyenne glissante]

    @around("GameModel.update", "GameModel.fire", "GameModel.load_level",
            "GameModel.spawn_monster", "LevelLoader.load", "Monster.update",
            "GameView.draw_scene", "GameController.step")
    def measure(self, jp, proceed):
        start = time.perf_counter()
        try:
            return proceed()
        finally:
            ms = (time.perf_counter() - start) * 1000
            self._record(jp.label, ms)
            if jp.label == "GameModel.update" and ms > self.slow_ms:
                self.slow_count += 1
                if self.slow_count <= self.max_slow_logs:
                    logging.getLogger("lila.profiler").warning(
                        "[PROFIL] image lente : GameModel.update a pris %.1f ms", ms)

    def _record(self, label, ms):
        s = self.stats.get(label)
        if s is None:
            self.stats[label] = [1, ms, ms, ms, ms]
        else:
            s[0] += 1
            s[1] += ms
            s[2], s[3] = min(s[2], ms), max(s[3], ms)
            s[4] += (ms - s[4]) * 0.05                # moyenne glissante pour l'affichage

    def recent(self, label):
        s = self.stats.get(label)
        return s[4] if s else 0.0

    def report(self):
        rows = sorted(self.stats.items(), key=lambda kv: -kv[1][1])
        lines = ["=== PROFIL DES OPÉRATIONS (temps en ms) ===",
                 f"{'opération':<28}{'appels':>8}{'total':>10}{'moy.':>9}{'min':>9}{'max':>9}"]
        for label, (count, total, low, high, _) in rows:
            lines.append(f"{label:<28}{count:>8}{total:>10.1f}{total / count:>9.3f}{low:>9.3f}{high:>9.3f}")
        step = self.stats.get("GameController.step")
        if step:
            avg = step[1] / step[0]
            lines.append(f"Image complète : {avg:.2f} ms en moyenne "
                         f"(budget {self.BUDGET_MS:.1f} ms pour {model.FPS} FPS)")
        lines.append(f"Images lentes (> {self.slow_ms:.0f} ms) : {self.slow_count}")
        return "\n".join(lines)

    def finish(self):
        if not self.stats:
            return
        text = self.report()
        _path(self.report_file).write_text(text + "\n", encoding="utf-8")
        print("\n" + text)


# ============================================================
#  3) SURVEILLANCE DES ÉVÈNEMENTS
# ============================================================
class Stats:
    """Un lot de compteurs (une partie, ou toute la session)."""

    def __init__(self):
        self.counts = Counter()
        self.kills_by, self.rewards_by = Counter(), Counter()
        self.best_combo = self.frames = 0

    @property
    def accuracy(self):
        return 100 * self.counts["hits"] / self.counts["bullets"] if self.counts["bullets"] else 0.0

    def as_dict(self):
        return {**self.counts, "frames": self.frames, "seconds": round(self.frames / model.FPS, 1),
                "accuracy_percent": round(self.accuracy, 1), "best_combo": self.best_combo,
                "kills_by_type": dict(self.kills_by), "rewards_by_type": dict(self.rewards_by)}

    def text(self, title):
        c = self.counts
        kinds = ", ".join(f"{k} {v}" for k, v in self.kills_by.most_common()) or "-"
        gifts = ", ".join(f"{k} {v}" for k, v in self.rewards_by.most_common()) or "-"
        return (f"--- {title} ({self.frames / model.FPS:.0f} s de jeu) ---\n"
                f"  Balles tirées {c['bullets']} | touches {c['hits']} | précision {self.accuracy:.0f}%\n"
                f"  Cauchemars vaincus {c['kills']} ({kinds}) | écrasés {c['stomps']} | meilleur combo x{self.best_combo}\n"
                f"  Récompenses {c['rewards']} ({gifts})\n"
                f"  Dégâts subis {c['damage']:.0f} | morts {c['deaths']} | niveaux réussis {c['levels']}")


class MonitoringAspect(Aspect):
    """Surveille les événements : met à jour les statistiques et RÉAGIT
    (messages « PREMIER SANG ! », « COMBO x3 ! », « PV BAS ! »...) sans que la
    logique d'origine ne le sache. Les messages passent par le canal du modèle
    (_message), donc la vue les affiche déjà."""

    def __init__(self, stats_file="logs/stats.json", combo_seconds=3.0, low_health=0.25):
        super().__init__()
        self.stats_file = stats_file
        self.combo_frames = int(combo_seconds * model.FPS)
        self.low_health = low_health
        self.total, self.run = Stats(), Stats()
        self.events = deque(maxlen=50)                # derniers événements (pour le HUD)
        self.combo, self.last_kill = 0, -10 ** 9

    # ---------- outils ----------
    def _count(self, key, n=1):
        self.run.counts[key] += n
        self.total.counts[key] += n

    def _note(self, text):
        self.events.append(text)

    def _shout(self, game, text, color, row=0):
        r = game.player.rect
        game._message(text, r.x - 30, r.y - 55 - 18 * row, color, 90)

    # ---------- cycle de vie ----------
    @after("GameModel.new_game")
    def new_game(self, jp):
        self.run = Stats()
        self.combo, self.last_kill = 0, -10 ** 9
        self._note("Nouvelle partie")

    @after("GameModel.update")
    def tick(self, jp):
        self.run.frames += 1
        self.total.frames += 1

    @after("GameModel.finish_level")
    def level_done(self, jp):
        self._count("levels")
        self._note(f"Niveau {jp.target.level_index + 1} réussi")

    # ---------- tirs ----------
    @around("GameModel._fire_unit")
    def bullets_fired(self, jp, proceed):
        before_n = len(jp.target.bullets)
        result = proceed()
        self._count("bullets", len(jp.target.bullets) - before_n)   # un fusil crée plusieurs balles
        return result

    @after_returning("Monster.take_damage")
    def monster_hit(self, jp):
        if jp.args[0] is model.ECRASEMENT:
            self._count("stomps")
        else:
            self._count("hits")

    # ---------- victoires ----------
    @after("GameModel._kill_monster")
    def monster_killed(self, jp):
        game, name = jp.target, type(jp.args[0]).__name__
        self._count("kills")
        for stats in (self.run, self.total):
            stats.kills_by[name] += 1
        now = self.run.frames
        self.combo = self.combo + 1 if now - self.last_kill <= self.combo_frames else 1
        self.last_kill = now
        for stats in (self.run, self.total):
            stats.best_combo = max(stats.best_combo, self.combo)
        kills = self.run.counts["kills"]
        self._note(f"{name} vaincu (série x{self.combo})")
        if kills == 1:
            self._shout(game, "PREMIER SANG !", model.JAUNE)
        elif self.combo >= 3:
            self._shout(game, f"COMBO x{self.combo} !", model.ORANGE)
        elif kills % 10 == 0:
            self._shout(game, f"{kills} CAUCHEMARS VAINCUS !", model.VERT)

    # ---------- récompenses et blessures ----------
    @after_returning("Reward.apply")
    def reward_taken(self, jp):
        name = type(jp.target).__name__
        self._count("rewards")
        for stats in (self.run, self.total):
            stats.rewards_by[name] += 1
        self._note(f"Récompense {name}")

    @around("GameModel._hurt_player")
    def hurt(self, jp, proceed):
        game, p = jp.target, jp.target.player
        before_hp = p.health
        result = proceed()
        self._after_hurt(game, p, before_hp)
        return result

    def _after_hurt(self, game, p, before_hp):
        lost = before_hp - p.health
        if lost <= 0:
            return
        self._count("damage", lost)
        self.combo = 0                                # être touché casse la série
        self._note(f"Lila blessée (-{lost:.0f} PV)")
        limit = self.low_health * p.MAX_HEALTH
        if p.is_dead():
            self._count("deaths")
            self._note("Lila est vaincue")
        elif before_hp > limit >= p.health:
            self._shout(game, "PV BAS !", model.ROUGE)

    # ---------- bilan ----------
    def summary(self):
        return self.run.text("Dernière partie") + "\n" + self.total.text("Toute la session")

    def finish(self):
        if not self.total.frames:
            return
        data = {"session": self.total.as_dict(), "last_game": self.run.as_dict()}
        _path(self.stats_file).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
        print("\n=== STATISTIQUES DE JEU ===\n" + self.summary())


# ============================================================
#  4) AFFICHAGE EN JEU (touches F1 / F2 / F3)
# ============================================================
class HudAspect(Aspect):
    """F1 : affiche/masque les mesures   F2 : écrit les rapports   F3 : coupe/rallume
    tous les autres aspects (on voit le jeu avec et sans AOP)."""
    ALWAYS_ON = True

    def __init__(self, visible=False):
        super().__init__()
        self.visible, self._font = visible, None

    @before("GameController.handle_key")
    def keys(self, jp):
        key = jp.args[0]
        if key == pygame.K_F1:
            self.visible = not self.visible
        elif key == pygame.K_F2:
            self.weaver.finish()
        elif key == pygame.K_F3:
            self.weaver.toggle()

    @after_returning("GameView.draw_scene")
    def draw(self, jp):
        if not self.visible:
            return
        screen = jp.target.screen
        prof, mon = self.weaver.find("ProfilingAspect"), self.weaver.find("MonitoringAspect")
        lines = [f"AOP {'ACTIF' if self.weaver.active else 'COUPÉ'}  F1 cacher|F2 rapport|F3 on/off"]
        if self.weaver.active:
            if prof:
                lines.append("image {:.2f} ms | update {:.2f} ms | dessin {:.2f} ms".format(
                    prof.recent("GameController.step"), prof.recent("GameModel.update"),
                    prof.recent("GameView.draw_scene")))
            if mon:
                c = mon.run.counts
                lines += [f"vaincus {c['kills']}   série x{mon.combo}   (record x{mon.run.best_combo})",
                          f"balles {c['bullets']}   touches {c['hits']}   précision {mon.run.accuracy:.0f}%",
                          f"dégâts subis {c['damage']:.0f}   récompenses {c['rewards']}"]
                lines += ["> " + e for e in list(mon.events)[-4:]]
        if self._font is None:
            self._font = pygame.font.SysFont("consolas,dejavusansmono,couriernew", 14)
        width = max(self._font.size(t)[0] for t in lines) + 14
        panel = pygame.Surface((width, 8 + 17 * len(lines)), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 170))
        for i, text in enumerate(lines):
            panel.blit(self._font.render(text, True, (120, 255, 160) if i else (255, 220, 0)), (7, 5 + 17 * i))
        screen.blit(panel, (screen.get_width() - width - 6, screen.get_height() - panel.get_height() - 6))