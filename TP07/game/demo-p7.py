"""Démonstration en console de la RÉFLEXION (TP7).

Lancer :  python demo_tp7.py
(aucune fenêtre : on montre seulement comment les objets sont créés à partir de noms)
"""
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import model
from model import REGISTRY, GameModel, LevelLoader, Monster, Reward, WorldFactory
from tutorial import Scenario


def titre(texte):
    print("\n" + "=" * 60 + f"\n{texte}\n" + "=" * 60)


titre("1) Créer des objets à partir de NOMS (texte)")
for nom in ("Dragon", "Zombie", "FastMonster"):
    monstre = REGISTRY.create(nom, Monster, 100, 200)
    print(f"  \"{nom}\" -> {type(monstre).__name__}  (PV {monstre.hp}, vitesse {monstre.speed})")
print("  \"INVINCIBLE_FRAMES\" ->", REGISTRY.value("INVINCIBLE_FRAMES"), "images")
print("  \"ARC\" ->", REGISTRY.value("ARC").name)
for faux in ("Licorne", "Monster", "Reward"):
    try:
        REGISTRY.create(faux, Monster, 0, 0)
    except ValueError as err:
        print(f"  \"{faux}\" -> erreur claire : {err}")

titre("2) Inspecter le jeu (inspect) : ce qui est disponible")
print("  monstres :", ", ".join(sorted(c.__name__ for c in REGISTRY.subclasses(Monster))))
print("  rewards  :", ", ".join(sorted(c.__name__ for c in REGISTRY.subclasses(Reward))))
print("  mondes   :", ", ".join(sorted(c.__name__ for c in REGISTRY.subclasses(WorldFactory))))
print("  paramètres d'un fichier de niveau :", REGISTRY.parameters(model.LevelConfig))

titre("3) Les niveaux sont des fichiers (levels/*.json)")
loader = LevelLoader()
game = GameModel()
for i, path in enumerate(game.levels):
    cfg = loader.load(path)
    print(f"  {path.name:12} -> niveau {i + 1} « {cfg.name} » : monde {type(cfg.world).__name__}, "
          f"{cfg.monster_count} monstres, décor {cfg.theme}")

titre("4) AJOUTER un niveau = ajouter un fichier (aucun code modifié)")
with tempfile.TemporaryDirectory() as tmp:
    dossier = Path(tmp)
    for p in loader.folder.glob("*.json"):
        (dossier / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    print("  niveaux avant :", len(LevelLoader(dossier).discover()))
    nouveau = {"order": 99, "name": "Niveau secret", "world": "SpaceWorldFactory",
               "length": 3000, "seed": 9, "monster_count": 5, "monsters": {"robot": 1},
               "extra_monsters": [{"class": "Dragon", "x": 1500}]}
    (dossier / "secret.json").write_text(json.dumps(nouveau), encoding="utf-8")
    secret = LevelLoader(dossier)
    print("  niveaux après :", len(secret.discover()), "->", secret.discover()[-1].name)
    test = GameModel(levels=secret.discover())
    test.level_index = len(test.levels) - 1
    test.load_level()
    kinds = sorted({type(m).__name__ for m in test.monsters})
    print("  niveau secret chargé : monstres =", kinds)

titre("5) Le tutoriel est un scénario lu dans un fichier")
scenario = Scenario.load()
print(f"  « {scenario.title} » : {len(scenario.steps)} étapes, niveau {scenario.level_file.name}")
for i, step in enumerate(scenario.steps, 1):
    texte = step.lines[0] if step.lines else "(action sans texte)"
    print(f"  {i:2}. {type(step).__name__:9} {step.LABEL:6} {texte}")