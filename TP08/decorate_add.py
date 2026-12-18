import inspect
import functools
from complexit import ComplexIt


def analyse(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print("Appel de :", func.__qualname__)
        print("Signature :", inspect.signature(func))
        print("Arguments :", args, kwargs)
        result = func(*args, **kwargs)
        print("Résultat :", result, "| type :", type(result).__name__)
        return result
    return wrapper


# On décore __add__ de ComplexIt
ComplexIt.__add__ = analyse(ComplexIt.__add__)

if __name__ == '__main__':
    a = ComplexIt(1, 3)
    b = ComplexIt(2, 4)
    print(a + b)

    # Analyse du module avec la réflexivité
    print("\nMéthodes de ComplexIt :")
    for name, member in inspect.getmembers(ComplexIt, inspect.isfunction):
        print(" -", name)
    print("\nAttributs de l'instance :", vars(a))
    print("Classe de base :", ComplexIt.__bases__)