# ===== Ajout dynamique d'attributs =====
class A:
    pass


# Dynamic adding of attribute to class A
A.x = 1
a = A()

# Dynamic adding of attribute to object a
a.y = 2

print("Attributes of class A: ", vars(A))
print("Attributes of instance a: ", vars(a))


# ===== Ajout dynamique d'une methode __init__ =====
def init(self):      # the function and argument can have any name
    self.x = 1


class A:
    pass


setattr(A, '__init__', init)
a = A()
print(a.x)


# ===== Modification de l'attribut __code__ =====
def test():
    return "Test old code"


print(test())
# ~ test.__code__ = (lambda x : print("Hello", x)).__code__
test.__code__ = (lambda: "Test new code").__code__
print(test())