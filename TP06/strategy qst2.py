from abc import ABC, abstractmethod


class StrategieCredit(ABC):
    @abstractmethod
    def total(self, montant, mois):
        pass


class SansInteret(StrategieCredit):         # crédit islamique / sans riba
    def total(self, montant, mois):
        return montant


class AvecInteret(StrategieCredit):
    def __init__(self, taux_annuel):
        self.taux = taux_annuel

    def total(self, montant, mois):
        return montant * (1 + self.taux * mois / 12)


class Credit:
    def __init__(self, montant, mois, strategie):
        self.montant, self.mois, self._s = montant, mois, strategie

    def calculer(self):
        t = self._s.total(self.montant, self.mois)
        print(f"Total à rembourser : {t:.2f} DA | mensualité : {t/self.mois:.2f} DA")


def main():
    Credit(120000, 12, SansInteret()).calculer()
    Credit(120000, 12, AvecInteret(0.05)).calculer()


if __name__ == '__main__':
    main()
