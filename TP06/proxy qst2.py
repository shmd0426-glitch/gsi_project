class DepotVisa:
    def deposer_dossier(self, dossier): pass

class Ambassade(DepotVisa):
    def deposer_dossier(self, dossier):
        print("Ambassade : traitement du dossier", dossier["nom"])

class SocieteSpecialisee(DepotVisa):    # Proxy
    def __init__(self, ambassade): self._amb = ambassade
    def deposer_dossier(self, dossier):
        if dossier.get("complet") and dossier.get("frais_payes"):
            print("Société : dossier vérifié, rendez-vous pris.")
            self._amb.deposer_dossier(dossier)
        else:
            print("Société : dossier incomplet, refusé.")