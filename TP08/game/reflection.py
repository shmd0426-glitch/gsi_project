"""TP7 - RÉFLEXION : créer des objets à partir de NOMS écrits dans des fichiers.

Le jeu ne connaît plus ses niveaux « en dur ». Un fichier JSON dit par exemple
    "world": "FantasyWorldFactory"      "class": "Dragon"
et ce module retrouve la classe correspondante au moment où on en a besoin
(getattr, importlib, inspect), puis crée l'objet.

Ce module est GÉNÉRIQUE : il n'importe ni model.py ni pygame. C'est le modèle
qui lui donne les modules dans lesquels chercher (voir model.REGISTRY).
Pour ajouter une classe à ton jeu, tu peux aussi écrire son nom complet dans un
fichier : "mon_module.MaClasse" (le module est alors importé dynamiquement).
"""
import importlib
import inspect
import json
from pathlib import Path


class ReflectionError(ValueError):
    """Erreur claire quand un nom écrit dans un fichier ne correspond à rien."""


class Registry:
    """Retrouve classes, fonctions et constantes à partir de leur nom (texte)."""

    def __init__(self, *modules):
        self.modules = list(modules)

    # ---------- recherche ----------
    def resolve(self, name):
        """Renvoie l'objet (classe, fonction, constante) qui porte ce nom.

        `name` = "Dragon" (cherché dans les modules enregistrés)
              ou "package.module.Dragon" (module importé dynamiquement)."""
        if not isinstance(name, str) or not name:
            raise ReflectionError(f"Nom invalide : {name!r}")
        if "." in name:
            module_name, attr = name.rsplit(".", 1)
            try:
                module = importlib.import_module(module_name)
            except ImportError as err:
                raise ReflectionError(f"Module introuvable : {module_name}") from err
            if hasattr(module, attr):
                return getattr(module, attr)
            raise ReflectionError(f"« {attr} » n'existe pas dans le module {module_name}")
        for module in self.modules:
            if hasattr(module, name):
                return getattr(module, name)
        raise ReflectionError(f"Nom inconnu : « {name} »")

    def find_class(self, name, base=None):
        """Comme resolve(), mais exige une classe concrète (et sous-classe de `base`)."""
        cls = self.resolve(name)
        if not inspect.isclass(cls):
            raise ReflectionError(f"« {name} » n'est pas une classe")
        if base is not None and not issubclass(cls, base):
            raise ReflectionError(f"« {name} » n'est pas un(e) {base.__name__}")
        if inspect.isabstract(cls):
            raise ReflectionError(f"« {name} » est abstraite : on ne peut pas la créer")
        return cls

    def create(self, name, base=None, *args, **kwargs):
        """Crée un objet à partir du NOM de sa classe."""
        return self.find_class(name, base)(*args, **kwargs)

    def value(self, spec):
        """Une valeur écrite dans un fichier : un nombre, ou le NOM d'une constante
        du jeu (ex. "INVINCIBLE_FRAMES", "ARC") qui est alors retrouvée par réflexion."""
        if isinstance(spec, str):
            try:
                return self.resolve(spec)
            except ReflectionError:
                return spec
        return spec

    # ---------- inspection ----------
    def subclasses(self, base):
        """Toutes les classes concrètes qui héritent de `base` (récursif)."""
        found = []
        for sub in base.__subclasses__():
            if not inspect.isabstract(sub):
                found.append(sub)
            found.extend(c for c in self.subclasses(sub) if c not in found)
        return found

    @staticmethod
    def parameters(cls):
        """Noms des paramètres du constructeur (inspect.signature)."""
        params = inspect.signature(cls.__init__).parameters
        return [name for name in params if name != "self"]

    @staticmethod
    def call(obj, method, *args):
        """Appelle obj.method(*args) à partir du NOM de la méthode."""
        func = getattr(obj, method, None)
        if not callable(func):
            raise ReflectionError(f"{type(obj).__name__} n'a pas de méthode « {method} »")
        return func(*args)


def read_json(path):
    """Lit un fichier JSON en donnant le nom du fichier si quelque chose cloche."""
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ReflectionError(f"Fichier introuvable : {path}") from None
    except json.JSONDecodeError as err:
        raise ReflectionError(f"{path.name} : JSON invalide ({err})") from err