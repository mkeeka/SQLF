from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from .fpl_api import (
    CATALOG_PATH,
    STANDINGS_PATH,
    fetch_fpl,
    fetch_gameweek_feeds,
    fetch_league_entries,
    live_player_points,
    save_snapshot,
    saved_fpl_data,
    snapshot_is_fresh,
    team_feed,
    valid_squad_picks,
)


LIVE_MAX_AGE = timedelta(minutes=5)
SETTLED_MAX_AGE = timedelta(days=1)


def analytics_options():
    key = f"analytics:options:{STANDINGS_PATH}"
    saved = saved_fpl_data(key)
    if snapshot_is_fresh(saved, LIVE_MAX_AGE):
        return saved["options"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        league_request = pool.submit(fetch_league_entries)
        catalog = team_feed(CATALOG_PATH, 900, "events", "elements")
        league = league_request.result()

    if league is None or catalog is None:
        return saved["options"] if saved is not None else None

    league_name, entries = league
    weeks = [
        week for week in catalog["events"]
        if week["is_current"] or week["finished"]
    ]
    names = {player["id"]: player["web_name"] for player in catalog["elements"]}
    options = league_name, entries, weeks, names
    save_snapshot(key, {"options": options})
    return options


def fetch_picks(entry_id, gameweek):
    data = fetch_fpl(f"entry/{entry_id}/event/{gameweek}/picks/", "picks", "event_history")
    if data is None:
        return None
    picks, history = data["picks"], data["event_history"]
    if (
        not valid_squad_picks(picks)
        or not isinstance(history, dict)
        or not {"event_transfers", "event_transfers_cost"} <= history.keys()
    ):
        return None
    return {
        "picks": [{"element": pick["element"], "multiplier": pick["multiplier"]} for pick in picks],
        "active_chip": data.get("active_chip"),
        "entry_history": {
            "event_transfers": history["event_transfers"],
            "event_transfers_cost": history["event_transfers_cost"],
        },
    }


def gameweek_data(week, entry_ids):
    gameweek = week["id"]
    key = f"analytics:week:{STANDINGS_PATH}:{week['deadline_time']}"
    saved = saved_fpl_data(key)
    settled = bool(week.get("data_checked"))
    max_age = SETTLED_MAX_AGE if settled else LIVE_MAX_AGE
    if (
        snapshot_is_fresh(saved, max_age)
        and saved["squads"].keys() == set(entry_ids)
        and saved["settled"] == settled
    ):
        return saved

    with ThreadPoolExecutor(max_workers=6) as pool:
        picks, live = fetch_gameweek_feeds(pool, gameweek, entry_ids, fetch_picks)
    squads = dict(zip(entry_ids, picks, strict=True))
    points = live_player_points(live)
    snapshot = {"squads": squads, "points": points, "settled": settled, "last_updated": None}
    if not squads or not squads_have_points(squads, points):
        return saved if saved is not None else snapshot

    return save_snapshot(key, snapshot)

def squads_have_points(squads, points):
    return all(
        squad is not None and all(pick["element"] in points for pick in squad["picks"])
        for squad in squads.values()
    )