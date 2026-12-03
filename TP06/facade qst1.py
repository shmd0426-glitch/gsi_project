class SiteDepartement:
    def afficher(self): print("Site du département : actualités, emplois du temps")

class ElearningInfo:
    def afficher(self): print("Plateforme e-learning Info : cours, TD, TP")

class ElearningUniv:
    def afficher(self): print("Plateforme e-learning de l'université : annonces")

class PagesFacebook:
    def afficher(self): print("Pages Facebook département / faculté / université")

class GroupesEtudiants:
    def afficher(self): print("Groupes d'étudiants : échanges et entraide")

class FacadeInfoEtudiant:
    def __init__(self):
        self._sources = [SiteDepartement(), ElearningInfo(), ElearningUniv(),
                         PagesFacebook(), GroupesEtudiants()]
    def afficher_tout(self):
        for s in self._sources:
            s.afficher()

def main():
    FacadeInfoEtudiant().afficher_tout()

if __name__ == '__main__':
    main()