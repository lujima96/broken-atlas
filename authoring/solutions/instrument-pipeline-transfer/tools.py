import functools


def retry(times, retry_on=(TimeoutError,)):
    if times < 1:
        raise ValueError("times must be positive")

    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on:
                    if attempt == times:
                        raise
        return wrapper
    return decorate


class transaction:
    def __init__(self, store):
        self.store = store

    def __enter__(self):
        self.snapshot = dict(self.store)
        return self.store

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.store.clear()
            self.store.update(self.snapshot)
        return False
