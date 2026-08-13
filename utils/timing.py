import time
from functools import wraps


def timeit(func):
    """Decorator to time a function."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        print(f"Function {func.__name__} took {end_time - start_time:.4f} seconds")
        return result

    return wrapper


last = 0


def timing(name):
    global last
    t = time.time()
    print(f"{name} took {t - last}s")
    last = t


def reset_timing():
    global last
    last = time.time()
