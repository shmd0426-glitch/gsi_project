from complexit import ComplexIt
# ~ import complexit


def main(args):
    a = ComplexIt(1, 5)
    b = ComplexIt(3, 2)

    # usual operations
    print(a)
    print(b)
    print(a + b)
    print(a - b)
    print(a * b)
    print(a / b)
    print(a <= b)

    # addition with integer
    x = a + 4.5
    y = a + ComplexIt(4.5, 0)
    print(x, y, x == y)

    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main(sys.argv))