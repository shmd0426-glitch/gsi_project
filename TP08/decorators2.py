def my_decorator(func):
    def wrapper(*args, **kwargs):
        print("Something is happening before the function is called.")
        print("Function called", func.__name__,
              " with arguments ", kwargs, args)
        func(*args, **kwargs)
        print("Something is happening after the function is called.")
    return wrapper


@my_decorator
def say_salam(name="Ahmed"):
    print("Salam!" + " ya " + name)


@my_decorator
def say_hello(name="Ahmed"):
    print("Hello!" + " ya " + name)


if __name__ == '__main__':
    say_salam(name="Ali")
    say_hello(name="Ali")