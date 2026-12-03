class SiteDepartement:                       # Subject
    def __init__(self):
        self._etudiants = set()
        self._dernier_post = None
    def inscrire(self, e):   self._etudiants.add(e)
    def desinscrire(self, e): self._etudiants.discard(e)
    def publier(self, titre):
        self._dernier_post = titre
        for e in self._etudiants:
            e.update(titre)

class Etudiant:                              # Observer
    def __init__(self, nom): self.nom = nom
    def update(self, post):
        print(f"[{self.nom}] Nouvelle publication : {post}")

def main():
    site = SiteDepartement()
    ali, sara = Etudiant("Ali"), Etudiant("Sara")
    site.inscrire(ali); site.inscrire(sara)
    site.publier("Emploi du temps S1")
    site.desinscrire(sara)
    site.publier("Résultats TP Design Patterns")

if __name__ == '__main__':
    main()