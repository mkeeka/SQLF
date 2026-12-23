import json
from urllib.request import urlopen

from django.core.cache import caches
from django.utils import timezone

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


def valid_squad_picks(picks):
    return (
        isinstance(picks, list)
        and len(picks) == 15
        and all(
            isinstance(pick, dict)
            and isinstance(pick.get("element"), int)
            and isinstance(pick.get("multiplier"), int)
            for pick in picks
        )
        and len({pick["element"] for pick in picks}) == 15
    )


def live_player_points(live):
    points = {}
    if live is not None and isinstance(live["elements"], list):
        for player in live["elements"]:
            try:
                player_id, total = player["id"], player["stats"]["total_points"]
            except (KeyError, TypeError):
                continue
            if isinstance(player_id, int) and isinstance(total, int):
                points[player_id] = total
    return points


def saved_fpl_data(key):
    return caches["fpl_backup"].get(key)


def save_snapshot(key, snapshot):
    snapshot["last_updated"] = timezone.now()
    caches["fpl_backup"].set(key, snapshot, timeout=None)
    return snapshot


def snapshot_is_fresh(snapshot, max_age):
    return snapshot is not None and timezone.now() - snapshot["last_updated"] < max_age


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