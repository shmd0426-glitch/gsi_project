# ===== Script 1 =====
a = 12
b = 13.57
c = True
d = 12 + 3j

print(type(a))
print(type(b))
print(type(c))
print(type(d))

# ===== Script 2 =====
mystr = 'Salam Alykom!'
mylist = [1, 2, 3, 4, 5, 6, 7]
mytuple = (80, 'TD', 15, 'Cours')

print(type(mystr))
print(type(mylist))
print(type(mytuple))

# ===== Script 3 =====
my_tuple = (10, 'Hello', 45, 'Hi')
my_dict = {1: 'One', 2: 'Two', 3: 'Three'}

if type(my_tuple) is not type(my_dict):
    print("Both variables have different object types.")
else:
    print("Same Object type")

# ===== Creation dynamique d'un type =====
a = type('Test', (object, ), dict(x='Hello', y=10, z='World'))

print(type(a))
print(vars(a))