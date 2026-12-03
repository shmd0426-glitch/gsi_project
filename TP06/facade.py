class Facade:
    """
    Know which subsystem classes are responsible for a request.
    Delegate client requests to appropriate subsystem objects.
    """

    def __init__(self):
        self._subsystem_1 = Subsystem1()
        self._subsystem_2 = Subsystem2()
        self._subsystem_3 = Subsystem3()

    def operation_retait_ccp(self):
        self._subsystem_1.operation1()

    def operation_virment_ccp(self):
        self._subsystem_1.operation2()

    def operation_fact_eau(self):
        self._subsystem_2.operation1()

    def operation_fact_elec_gaz(self):
        self._subsystem_3.operation1()


class Subsystem1:
    """
    Implement subsystem functionality.
    Handle work assigned by the Facade object.
    Have no knowledge of the facade; that is,
    they keep no references to it.
    """

    def operation1(self):
        print("operation retrait ccp")

    def operation2(self):
        print("operation vierment ccp")


class Subsystem2:
    """
    Implement subsystem functionality.
    Handle work assigned by the Facade object.
    Have no knowledge of the facade; that is, they keep no references to
    it.
    """

    def operation1(self):
        print("operation payment facture de l'eau ADE")


class Subsystem3:
    """
    Implement subsystem functionality.
    Handle work assigned by the Facade object.
    Have no knowledge of the facade; that is, they keep no references to
    it.
    """

    def operation1(self):
        print("operation payment facture de Eletcricité/gaz Sonelgaz")


def main():
    facade = Facade()
    facade.operation_retait_ccp()
    facade.operation_virment_ccp()
    facade.operation_fact_eau()
    facade.operation_fact_elec_gaz()


if __name__ == "__main__":
    main()
