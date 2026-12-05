"""Retry with exponential backoff for temporary API errors."""

import random
import time
from collections.abc import Callable

from google.genai import errors

# Rate limit, server error and overload: worth trying again.
RETRYABLE = {429, 500, 503}


def with_retry[T](fn: Callable[[], T], max_attempts: int = 4) -> T:
    """Call fn and return its result, retrying temporary API errors.

    The wait doubles each time (about 2s, 4s, 8s). Random jitter stops many
    clients from retrying at the same moment. Other errors are raised at once.
    """
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except errors.APIError as e:
            if e.code not in RETRYABLE or attempt == max_attempts:
                raise  # permanent, or out of attempts
            wait = 2**attempt + random.uniform(0, 1)  # backoff + jitter
            print(f"\n[{e.code} error, retrying in {wait:.1f}s...]")
            time.sleep(wait)
    raise ValueError("max_attempts must be at least 1")
