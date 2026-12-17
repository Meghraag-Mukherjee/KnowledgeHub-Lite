import time
import random

from functools import wraps


class TransientError(Exception):
    pass


class PermanentError(Exception):
    pass


class ValidationError(Exception):
    pass


class NotFoundError(Exception):
    pass


class PermissionDeniedError(Exception):
    pass


def retry_transient(
    max_retries=2,
    base_delay=1,
    max_delay=4
):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            for attempt in range(max_retries + 1):

                try:
                    return func(*args, **kwargs)

                except TransientError:

                    if attempt >= max_retries:
                        raise

                    delay = min(
                        base_delay * (2 ** attempt),
                        max_delay
                    )

                    jitter = random.uniform(0, 0.2)

                    time.sleep(delay + jitter)

        return wrapper

    return decorator