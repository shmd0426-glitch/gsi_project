from abc import ABC, abstractmethod

class StrategiePassage(ABC):
    @abstractmethod
    def peut_passer(self, moyenne, credits): pass

class PassageLicence(StrategiePassage):
    def peut_passer(self, moyenne, credits):
        return moyenne >= 10 or credits >= 30   # admis par moyenne ou compensation par crédits

class PassageMaster(StrategiePassage):
    def peut_passer(self, moyenne, credits):
        return moyenne >= 10 and credits >= 45

class Etudiant:
    def __init__(self, nom, moyenne, credits, strategie):
        self.nom, self.moyenne, self.credits = nom, moyenne, credits
        self._strategie = strategie
    def passage(self):
        ok = self._strategie.peut_passer(self.moyenne, self.credits)
        print(f"{self.nom} : {'admis' if ok else 'ajourné'}")

def main():
    Etudiant("Ali", 11.5, 30, PassageLicence()).passage()
    Etudiant("Sara", 12, 40, PassageMaster()).passage()
    Etudiant("Karim", 13, 50, PassageMaster()).passage()

if __name__ == '__main__':
    main()