# ===== callable() =====
print("Is str callable? ", callable(str))      # str class
print("Is len callable? ", callable(len))      # len function
print("Is list callable? ", callable(list))    # list class

num = 10
print("Is variable callable? ", callable(num))


# ===== Script 1 : sans __call__ =====
class student:
    def greet(self):
        print("Hello there")


std = student()
print("Is student class callable? ", callable(student))
print("Is student.greet() callable? ", callable(std.greet))
print("Is student instance callable? ", callable(std))


# ===== Script 2 : avec __call__ =====
class student:
    def greet(self):
        print("Hello there")

    def __call__(self):
        print("Hello, I am a student.")


std = student()
print("Is student instance callable? ", callable(std))
print(std())