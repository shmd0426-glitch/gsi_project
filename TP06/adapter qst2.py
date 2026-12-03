from abc import ABC, abstractmethod

class DateStockee:                      # Adapté
    def __init__(self, date_str):       # "2026/12/01"
        self.annee, self.mois, self.jour = date_str.split("/")

class AffichageDate(ABC):               # Cible
    @abstractmethod
    def afficher(self): pass

class DateMMDDYYYY(AffichageDate):      # Adaptateur 1
    def __init__(self, d): self.d = d
    def afficher(self):
        return f"{self.d.mois}/{self.d.jour}/{self.d.annee}"

class DateDDMMYYYY(AffichageDate):      # Adaptateur 2
    def __init__(self, d): self.d = d
    def afficher(self):
        return f"{self.d.jour}/{self.d.mois}/{self.d.annee}"

def main():
    d = DateStockee("2026/12/01")
    for a in (DateMMDDYYYY(d), DateDDMMYYYY(d)):
        print(a.afficher())

if __name__ == '__main__':
    main()