def calculate(x, y, op='sum'):
    # accepte les entiers et les reels
    if not (isinstance(x, (int, float)) and isinstance(y, (int, float))):
        print(f'Invalid Types of Arguments - x:{type(x)}, y:{type(y)}')
        raise TypeError('Incompatible types of arguments, must be integers or floats')
    if op == 'diff':
        return x - y
    if op == 'mult':
        return x * y
    # default is sum
    return x + y


print(calculate(3, 4.5))
print(calculate(10, 2.5, 'mult'))
print(calculate(5, 2, 'diff'))
print(calculate(5, 'a'))