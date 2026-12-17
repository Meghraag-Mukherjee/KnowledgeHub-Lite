from copy import deepcopy

CACHE = {}
MAX_CACHE_SIZE = 100


def get_cached_result(key):
    result = CACHE.get(key)

    if result is None:
        return None

    return deepcopy(result)


def save_cached_result(key, result):
    if len(CACHE) >= MAX_CACHE_SIZE:
        CACHE.clear()

    CACHE[key] = deepcopy(result)


def clear_cache():
    CACHE.clear()