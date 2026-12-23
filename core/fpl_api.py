import json
from urllib.request import urlopen

from django.core.cache import caches

CATALOG_PATH = "bootstrap-static/"
STANDINGS_PATH = "leagues-classic/708701/standings/"


def fetch_fpl(path, *fields, expected_type=dict):
    url = f"https://fantasy.premierleague.com/api/{path}"
    try:
        with urlopen(url, timeout=5) as response:
            data = json.load(response)
    except (OSError, ValueError):
        return None

    if isinstance(data, expected_type) and all(field in data for field in fields):
        return data
    return None


def saved_fpl_data(key):
    return caches["fpl_backup"].get(key)


def save_or_restore(path, data):
    if data is None:
        return saved_fpl_data(path)

    caches["fpl_backup"].set(path, data, timeout=None)
    return data


def team_feed(path, ttl, *fields):
    cache = caches["default"]
    key = f"team:{path}"
    data = cache.get(key)
    if data is None:
        data = fetch_fpl(path, *fields)
        if data is not None:
            cache.set(key, data, ttl)
    return data