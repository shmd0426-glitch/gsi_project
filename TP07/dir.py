import random

# ===== dir() sur un module =====
print("The random library's contents are as follows::")
print(dir(random))

# ===== dir() sur une variable =====
number = [1, 2, 3]
print(dir(number))

# ===== Re-test : list, dict, float, sans parametre =====
print(dir([1, 2, 3]))
print(dir({'a': 1, 'b': 2}))
print(dir(3.14))
print(dir())


# ===== dir() sur une classe =====
class Student():
    def __init__(self, x):
        self.x = x


# Calling function
att = dir(Student)
print(att)


# ===== Personnalisation de dir() =====
class Student2():
    def __init__(self, x):
        self.x = x

    def __dir__(self):
        return [10, 20, 30]


s = Student2(1)
att = dir(s)
print(att)