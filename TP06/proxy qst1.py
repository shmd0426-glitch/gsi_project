class Acces:
    def entrer(self, personne): pass

class Stade(Acces):                     # RealSubject
    def entrer(self, personne):
        print(f"{personne['nom']} entre dans le stade.")

class ProxyPassSanitaire(Acces):        # Proxy
    def __init__(self, stade):
        self._stade = stade
    def entrer(self, personne):
        if self.verifier_pass(personne):
            self._stade.entrer(personne)
            self.journaliser(personne)
        else:
            print(f"Accès refusé à {personne['nom']} : pass sanitaire invalide.")
    def verifier_pass(self, p):
        return p.get("vaccine") or p.get("test_negatif")
    def journaliser(self, p):
        print(f"Log : entrée de {p['nom']} enregistrée.")

def main():
    proxy = ProxyPassSanitaire(Stade())
    proxy.entrer({"nom": "Ali", "vaccine": True})
    proxy.entrer({"nom": "Sara", "vaccine": False, "test_negatif": False})

if __name__ == '__main__':
    main()