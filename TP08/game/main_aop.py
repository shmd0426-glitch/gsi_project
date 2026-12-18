"""TP8 - Lance le jeu AVEC les aspects (journal, profilage, surveillance).

    python main_aop.py

model.py, view.py et controller.py ne sont pas modifiés : les aspects sont
tissés AVANT de lancer le jeu (voir aop.py). Pour jouer sans aspects :
python main.py
"""
from pathlib import Path

import aop
import aspects
import controller
import model
import reflection
import view

CONFIG = Path(__file__).parent / "aop_config" / "aspects.json"


def install():
    """Tisse les aspects décrits dans aop_config/aspects.json et renvoie le tisseur."""
    weaver = aop.Weaver(reflection.Registry(model, view, controller))   # où chercher les classes du jeu
    for aspect in aop.load_aspects(CONFIG, reflection.Registry(aspects)):
        weaver.weave(aspect)
    return weaver


if __name__ == "__main__":
    weaver = install()
    print("[AOP] aspects tissés :", ", ".join(type(a).__name__ for a in weaver.aspects))
    print("[AOP] touches en jeu : H = panneau | L = rapports | O = aspects on/off")
    controller.GameController().run()
    weaver.finish()