import aspectlib
import aspectlib.debug
import sys
from complexit import ComplexIt


if __name__ == '__main__':

    with aspectlib.weave(ComplexIt.__add__,
                         aspectlib.debug.log(print_to=sys.stdout,
                                             stacktrace=None),
                         lazy=True):
        a = ComplexIt(1, 3)
        b = ComplexIt(2, 4)
        print(a + b)