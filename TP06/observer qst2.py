class Calendrier:                            # Subject
    def __init__(self):
        self._abonnes = []
    def s_abonner(self, u):  self._abonnes.append(u)
    def se_desabonner(self, u): self._abonnes.remove(u)
    def ajouter_evenement(self, date, titre):
        self.notifier(f"Rappel {date} : {titre}")
    def notifier(self, msg):
        for u in self._abonnes:
            u.update(msg)

class Utilisateur:                           # Observer
    def __init__(self, nom): self.nom = nom
    def update(self, msg):
        print(f"{self.nom} reçoit -> {msg}")

def main():
    cal = Calendrier()
    a, b = Utilisateur("Ahmed"), Utilisateur("Salem")
    cal.s_abonner(a); cal.s_abonner(b)
    cal.ajouter_evenement("05/12/2026", "Examen Design Patterns")
    cal.se_desabonner(b)
    cal.ajouter_evenement("10/12/2026", "Rendu du TP")

if __name__ == '__main__':
    main()