"""TP8 - PROGRAMMATION ORIENTÉE ASPECT (AOP) : le moteur.

Idée : certaines préoccupations (journal, mesure du temps, surveillance) se
retrouvent PARTOUT dans le jeu. Au lieu de les écrire dans model.py (code
« emmêlé »), on les écrit à part, dans des ASPECTS, et le TISSEUR (Weaver)
les insère autour des méthodes du jeu au démarrage. Le code du jeu n'est
JAMAIS modifié : il ne sait même pas qu'il est observé.

Vocabulaire :
  Aspect     : une classe qui regroupe des conseils (advice) sur un même sujet
  Advice     : une méthode de l'aspect, exécutée autour d'une méthode du jeu
               @before          avant la méthode
               @after_returning après, si tout s'est bien passé (jp.result)
               @after_throwing  après, si une exception a eu lieu (jp.exception)
               @after           après, quoi qu'il arrive (finally)
               @around          autour : l'aspect appelle lui-même proceed()
  Pointcut   : "Classe.methode" (les jokers * et ? sont permis). Une classe
               couvre aussi ses sous-classes : "Monster.update" atteint Dragon.update...
  JoinPoint  : l'appel en cours (cible, arguments, résultat...)
  Weaver     : le tisseur qui remplace chaque méthode ciblée par une enveloppe

Ce module est GÉNÉRIQUE (comme reflection.py) : il n'importe ni model.py ni pygame.
Les classes sont retrouvées par RÉFLEXION (TP7), les aspects sont décrits dans
un fichier JSON : ajouter un aspect = écrire une classe + une ligne dans le fichier.
"""
import fnmatch
import functools
import inspect
import sys

import reflection


class AOPError(ValueError):
    """Erreur claire (pointcut qui ne vise rien, aspect mal décrit...)."""


# ============================================================
#  Les annotations : @before("Classe.methode"), etc.
# ============================================================
def _advice(kind):
    def decorator(*pointcuts):
        def mark(func):
            func.__dict__.setdefault("__advice__", []).extend((kind, p) for p in pointcuts)
            return func
        return mark
    return decorator


before = _advice("before")
after_returning = _advice("after_returning")
after_throwing = _advice("after_throwing")
after = _advice("after")
around = _advice("around")


class JoinPoint:
    """Ce que voit un conseil : l'appel intercepté."""

    def __init__(self, target, method, args, kwargs):
        self.target, self.method, self.args, self.kwargs = target, method, args, kwargs
        self.result = self.exception = None

    @property
    def label(self):
        """Ex. « GameModel.fire » (nom réel de la classe de l'objet)."""
        return f"{type(self.target).__name__}.{self.method}"


class Aspect:
    """Classe de base : hérite-en et marque tes méthodes avec @before, @around..."""
    ALWAYS_ON = False                   # True : le basculement global ne la coupe pas

    def __init__(self):
        self.enabled = True
        self.weaver = None

    def advices(self):
        for name, func in inspect.getmembers(type(self), inspect.isfunction):
            for kind, pointcut in func.__dict__.get("__advice__", []):
                yield kind, pointcut, getattr(self, name)

    def finish(self):
        """Appelé en fin de partie (ou sur demande) : écrire un rapport, etc."""


# ============================================================
#  Le tisseur
# ============================================================
class Weaver:
    def __init__(self, registry):
        self.registry = registry                # où chercher les classes du jeu (réflexion)
        self.aspects, self.active = [], True
        self._woven = []                        # (classe, nom, méthode d'origine)
        self._reported = set()

    # ---------- tissage ----------
    def weave(self, aspect):
        """Insère tous les conseils de l'aspect. Renvoie le nombre de méthodes enveloppées."""
        aspect.weaver = self
        total = 0
        for kind, pointcut, advice in aspect.advices():
            n = self._weave_advice(aspect, kind, pointcut, advice)
            if n == 0:
                raise AOPError(f"{type(aspect).__name__}.{advice.__name__} : "
                               f"le pointcut « {pointcut} » ne vise aucune méthode")
            total += n
        self.aspects.append(aspect)
        return total

    def _weave_advice(self, aspect, kind, pointcut, advice):
        if "." not in pointcut:
            raise AOPError(f"Pointcut invalide « {pointcut} » (attendu : Classe.methode)")
        class_name, pattern = pointcut.rsplit(".", 1)
        try:
            base = self.registry.resolve(class_name)
        except reflection.ReflectionError as err:
            raise AOPError(f"Pointcut « {pointcut} » : {err}") from err
        if not inspect.isclass(base):
            raise AOPError(f"Pointcut « {pointcut} » : « {class_name} » n'est pas une classe")
        running, count = {}, 0                  # running : évite de conseiller 2 fois un appel super()
        for cls in self._family(base):
            for name, attr in list(vars(cls).items()):
                if not inspect.isfunction(attr):
                    continue
                if name.startswith("__") and name != pattern:
                    continue
                if fnmatch.fnmatchcase(name, pattern):
                    setattr(cls, name, self._wrap(attr, name, kind, aspect, advice, running))
                    self._woven.append((cls, name, attr))
                    count += 1
        return count

    @staticmethod
    def _family(cls, seen=None):
        seen = set() if seen is None else seen
        if cls not in seen:
            seen.add(cls)
            yield cls
            for sub in cls.__subclasses__():
                yield from Weaver._family(sub, seen)

    def _wrap(self, func, name, kind, aspect, advice, running):
        weaver = self

        @functools.wraps(func)
        def wrapper(target, *args, **kwargs):
            key = id(target)
            if not aspect.enabled or key in running:
                return func(target, *args, **kwargs)
            running[key] = True
            jp = JoinPoint(target, name, args, kwargs)
            try:
                if kind == "around":
                    def proceed(*a, **k):
                        return func(target, *(a or args), **(k or kwargs))
                    return advice(jp, proceed)
                if kind == "before":
                    weaver._run(aspect, advice, jp)
                try:
                    jp.result = func(target, *args, **kwargs)
                except Exception as err:
                    jp.exception = err
                    if kind == "after_throwing":
                        weaver._run(aspect, advice, jp)
                    raise
                finally:
                    if kind == "after":
                        weaver._run(aspect, advice, jp)
                if kind == "after_returning":
                    weaver._run(aspect, advice, jp)
                return jp.result
            finally:
                running.pop(key, None)

        wrapper.__aop_original__ = func
        return wrapper

    def _run(self, aspect, advice, jp):
        """Un conseil qui plante ne doit jamais faire planter le jeu."""
        try:
            advice(jp)
        except Exception as err:                       # noqa: BLE001
            tag = (type(aspect).__name__, advice.__name__)
            if tag not in self._reported:
                self._reported.add(tag)
                print(f"[AOP] {tag[0]}.{tag[1]} a échoué : {err!r}", file=sys.stderr)

    # ---------- gestion ----------
    def find(self, class_name):
        """Retrouve un aspect déjà tissé (pour que deux aspects coopèrent)."""
        return next((a for a in self.aspects if type(a).__name__ == class_name), None)

    def toggle(self):
        """Allume / éteint tous les aspects (sauf ceux marqués ALWAYS_ON)."""
        self.active = not self.active
        for aspect in self.aspects:
            if not aspect.ALWAYS_ON:
                aspect.enabled = self.active
        return self.active

    def finish(self):
        for aspect in self.aspects:
            aspect.finish()

    def unweave(self):
        """Remet le jeu exactement comme avant : preuve que son code n'a pas bougé."""
        for cls, name, original in reversed(self._woven):
            setattr(cls, name, original)
        self._woven.clear()
        self.aspects.clear()


def load_aspects(path, registry):
    """Lit le fichier JSON et crée les aspects (leur classe est retrouvée par son NOM)."""
    data = reflection.read_json(path)
    aspects = []
    for i, spec in enumerate(data.get("aspects", []), 1):
        options = dict(spec)
        name = options.pop("class", None)
        if not options.pop("enabled", True):
            continue
        try:
            aspects.append(registry.create(name, Aspect, **options))
        except (reflection.ReflectionError, TypeError) as err:
            raise AOPError(f"{path.name}, aspect {i} : {err}") from err
    return aspects