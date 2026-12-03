"""Démonstration en console des trois design patterns du TP6.

Lancer :  python demo_tp6.py
(aucune fenêtre : on affiche seulement ce que les patterns font)
"""
from model import (ABILITY_FRAMES, FPS, INVINCIBLE_FRAMES, AttackAbility, GameModel, InvincibilityAbility,
                   SpeedAbility, THEME_STYLES, ThemeFacade)


def titre(texte):
    print("\n" + "=" * 60 + f"\n{texte}\n" + "=" * 60)


# ------------------------------------------------------------------
titre("1) FAÇADE : un seul appel change tout le thème")
facade = ThemeFacade()
for name in ThemeFacade.ORDER:
    label = facade.select(name)
    print(f"\nthème « {label} »")
    print("  décor     :", facade.background_look.name or "(celui du monde)")
    print("  joueur    : robe", facade.player_look.palette[0])
    print("  monstres  :", facade.monster_look.tint or "(couleur d'origine)")
    print("  tirs      :", facade.bullet_look.color or "(couleur de l'arme)")
    print("  rewards   :", facade.reward_look.shape)
    print("  musique   :", facade.sound_look.music or "(celle du monde)")

# ------------------------------------------------------------------
titre("2) DECORATOR : pouvoirs temporaires empilés")
game = GameModel()
p = game.player
print("Au départ        :", p.ability.active() or "aucun pouvoir",
      "| vitesse x", p.ability.speed_multiplier())
p.add_ability(InvincibilityAbility, INVINCIBLE_FRAMES)
p.add_ability(SpeedAbility, 5 * FPS)
p.add_ability(AttackAbility, 10 * FPS)
print("Après 3 rewards  :", [(n, f // FPS) for n, f in p.ability.active()])
print("  invincible =", p.ability.is_invincible(),
      "| vitesse x", p.ability.speed_multiplier(),
      "| attaque x", p.ability.damage_multiplier())
print("  le joueur est touché :", "oui" if p.hit(20) else "non (invincible)", "| PV =", p.health)
temps = 0
for sec in (5, 5, 50):                 # on fait avancer le temps : 5 s, 10 s puis 60 s
    for _ in range(sec * FPS):
        p.tick()
    temps += sec
    print(f"Après {temps:>2} s       :", [(n, f // FPS + 1) for n, f in p.ability.active()] or "aucun pouvoir")
print("  le joueur est touché :", "oui" if p.hit(20) else "non", "| PV =", p.health)

# ------------------------------------------------------------------
titre("3) COMPOSITE : le joueur et ses copies")
game = GameModel()
print("\n".join(game.squad.describe()))
game.squad.duplicate()
print("\nAprès le reward « D » :")
print("\n".join(game.squad.describe()))
print("\nJoueurs dans le groupe :", len(game.squad.units()))
game.fire()
print("Un seul appel fire() -> projectiles créés :", len(game.bullets))
game.bullets.clear()
copie = game.squad.clones()[0]
copie.hit()
game.squad.tick()
print("Une copie est touchée -> joueurs restants :", len(game.squad.units()))
for _ in range(60 * FPS):
    game.squad.tick()
print("Après 60 s -> joueurs restants :", len(game.squad.units()))
print("\n".join(game.squad.describe()))