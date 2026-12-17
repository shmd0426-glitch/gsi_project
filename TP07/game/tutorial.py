"""TP7 - TUTORIEL INTERACTIF lu dans un fichier (tutorial/scenario.json).

Le scénario est un fichier : une liste d'étapes. Chaque étape a un "type"
("say", "demo", "wait", "do") et la classe qui la joue est retrouvée par
RÉFLEXION (type "demo" -> classe StepDemo). Pour inventer une nouvelle sorte
d'étape, il suffit d'écrire une classe StepXxx : aucun autre code à changer.

  say   : affiche un texte (ENTRÉE pour continuer, ou "frames" pour un délai)
  demo  : DÉMO - le jeu joue tout seul (script d'entrées : dx, jump, fire, frames)
  wait  : À TOI - attend que le joueur fasse l'action ("until" -> cond_<nom>)
  do    : fait agir le modèle : "call" (méthode par son nom), "monster", "reward"
"""
import sys
from pathlib import Path

import reflection

TUTORIAL_DIR = Path(__file__).parent / "tutorial"
REGISTRY = reflection.Registry(sys.modules[__name__])


class Controls:
    """Ce que le joueur (ou la démo) demande pendant une image."""
    def __init__(self, dx=0, jump=False, fire=False, target=None):
        self.dx, self.jump, self.fire, self.target = dx, jump, fire, target


IDLE = Controls()


class Step:
    LABEL = ""

    def __init__(self, spec):
        text = spec.get("text", [])
        self.lines = [text] if isinstance(text, str) else list(text)
        self.spec, self.frame = spec, 0

    def start(self, run):
        self.frame = 0

    def update(self, run, user):
        """Renvoie (Controls à appliquer, étape terminée ?)."""
        raise NotImplementedError


class StepSay(Step):
    LABEL = "INFO"

    def update(self, run, user):
        self.frame += 1
        return user, self.frame >= self.spec.get("frames", 10 ** 9)


class StepDemo(Step):
    LABEL = "DÉMO"

    def start(self, run):
        super().start(run)
        self.timeline = []
        for entry in self.spec["script"]:
            c = Controls(entry.get("dx", 0), entry.get("jump", False), entry.get("fire", False))
            self.timeline += [c] * entry["frames"]

    def update(self, run, user):
        c = self.timeline[self.frame] if self.frame < len(self.timeline) else IDLE
        self.frame += 1
        return c, self.frame >= len(self.timeline)


class StepWait(Step):
    LABEL = "À TOI"

    def start(self, run):
        super().start(run)
        run.begin_watch()

    def update(self, run, user):
        return user, run.check(self.spec["until"])


class StepDo(Step):
    """Agit sur le modèle, sans rien afficher. Tout est retrouvé par son NOM."""

    def update(self, run, user):
        m, spec = run.model, self.spec
        if "call" in spec:                                   # une méthode du modèle, par son nom
            reflection.Registry.call(m, spec["call"], *spec.get("args", []))
        if "monster" in spec:                                # une classe de monstre, par son nom
            s = spec["monster"]
            m.monsters.append(m.make_monster(s["class"], m.player.rect.centerx + s["dx"], s.get("y")))
        if "reward" in spec:                                 # une classe de reward, par son nom
            s = spec["reward"]
            m.rewards.append(m.make_reward(s["class"], m.player.rect.centerx + s["dx"],
                                           s.get("y"), s.get("value")))
        return IDLE, True


class Scenario:
    """Le scénario lu dans le fichier : un titre, un niveau et la liste des étapes."""

    def __init__(self, title, level_file, steps):
        self.title, self.level_file, self.steps = title, level_file, steps

    @classmethod
    def load(cls, path=TUTORIAL_DIR / "scenario.json"):
        path = Path(path)
        data = reflection.read_json(path)
        steps = []
        for i, spec in enumerate(data["steps"], 1):
            kind = "Step" + spec["type"].capitalize()          # "demo" -> StepDemo
            try:
                steps.append(REGISTRY.create(kind, Step, spec))
            except reflection.ReflectionError as err:
                raise reflection.ReflectionError(f"{path.name}, étape {i} : {err}") from err
        return cls(data.get("title", "Tutoriel"), path.parent / data["level"], steps)


class TutorialRunner:
    """Exécute le scénario étape par étape, par-dessus le vrai modèle du jeu."""

    def __init__(self, model, scenario):
        self.model, self.scenario = model, scenario
        self.steps, self.index, self.finished = scenario.steps, 0, False
        self.shown = None                       # dernière étape qui avait un texte
        self._skip, self.seen = False, set()
        self.begin_watch()
        self._enter(0)

    def _enter(self, index):
        self.index = index
        if index >= len(self.steps):
            self.finished = True
            return
        step = self.steps[index]
        step.start(self)
        if step.lines:
            self.shown = step

    @property
    def current(self):
        return self.steps[min(self.index, len(self.steps) - 1)]

    def skip(self):
        self._skip = True

    def notice(self, sound):
        """Le contrôleur nous dit quels événements ("jump", "shoot", "kill"...) viennent d'arriver."""
        self.seen.add(sound)

    # ---------- conditions « À TOI » : cond_<nom>, retrouvées par réflexion ----------
    def begin_watch(self):
        p = self.model.player
        self.seen = set()
        self._start_x, self._start_weapon = p.rect.centerx, p.weapon_index

    def check(self, name):
        cond = getattr(self, "cond_" + name, None)
        if cond is None:
            raise reflection.ReflectionError(f"Condition inconnue : « {name} »")
        return cond()

    def cond_moved(self):
        return abs(self.model.player.rect.centerx - self._start_x) > 160

    def cond_jumped(self):
        return "jump" in self.seen

    def cond_fired(self):
        return "shoot" in self.seen

    def cond_killed(self):
        return "kill" in self.seen

    def cond_picked(self):
        return "pickup" in self.seen

    def cond_weapon(self):
        return self.model.player.weapon_index != self._start_weapon

    # ---------- une image du tutoriel ----------
    def update(self, user):
        if self.finished:
            return
        m = self.model
        controls, done = self.current.update(self, user)
        if self._skip and self.current.LABEL:
            done = True
        self._skip = False
        m.set_input(controls.dx, controls.jump)
        if controls.fire:
            m.fire(controls.target)
        m.player.health = max(m.player.health, 1.0)       # le tutoriel ne tue pas
        if done:
            self._enter(self.index + 1)

    @property
    def progress(self):
        talk = [s for s in self.steps if s.lines]
        step = self.shown
        return (talk.index(step) + 1 if step in talk else 0), len(talk)