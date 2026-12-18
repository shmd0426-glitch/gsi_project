"""Démonstration en console de l'AOP (TP8).

Lancer :  python demo_tp8.py
(aucune fenêtre : on fait jouer le modèle tout seul pendant quelques secondes)
"""
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import controller
import model
import reflection
import view
from main_aop import install


def titre(texte):
    print("\n" + "=" * 60 + f"\n{texte}\n" + "=" * 60)


def jouer(game, images, graine=3):
    """Une partie automatique : Lila avance, saute et tire."""
    rng = random.Random(graine)
    for frame in range(images):
        game.set_input(1 if frame % 400 < 300 else -1, frame % 70 < 8)
        game.fire()
        if frame % 120 == 0:
            game.spawn_monster()
        game.player.health = max(game.player.health, 30)       # Lila ne meurt pas pendant la démo
        game.update()


titre("1) AVANT : les méthodes du jeu sont intactes")
print("  GameModel.fire enveloppée ?", hasattr(model.GameModel.fire, "__aop_original__"))

titre("2) On tisse les aspects (aop_config/aspects.json)")
weaver = install()
for aspect in weaver.aspects:
    print(f"  {type(aspect).__name__}")
print("  GameModel.fire enveloppée ?", hasattr(model.GameModel.fire, "__aop_original__"))

titre("3) On joue : le journal (console) réagit, sans une ligne modifiée dans model.py")
game = model.GameModel()
jouer(game, 700)

titre("4) Rapports (profilage + statistiques)")
weaver.finish()

titre("5) On détisse : le jeu est exactement comme avant")
weaver.unweave()
print("  GameModel.fire enveloppée ?", hasattr(model.GameModel.fire, "__aop_original__"))
print("  Plus aucun message de journal pendant cette partie :")
jouer(model.GameModel(), 200)
print("  (rien)")