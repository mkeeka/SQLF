from datetime import timedelta

from .fpl_api import (
    CATALOG_PATH,
    live_player_points,
    save_snapshot,
    saved_fpl_data,
    snapshot_is_fresh,
    team_feed,
    valid_squad_picks,
)


CATALOG_MAX_AGE = timedelta(minutes=15)
TEAM_MAX_AGE = timedelta(minutes=5)


def team_catalog():
    key = "team:catalog"
    saved = saved_fpl_data(key)
    if snapshot_is_fresh(saved, CATALOG_MAX_AGE):
        return saved["catalog"]

    data = team_feed(CATALOG_PATH, int(CATALOG_MAX_AGE.total_seconds()), "events", "elements")
    if (
        data is None
        or not all(isinstance(data[field], list) and data[field] for field in ("events", "elements"))
        or not all(
            isinstance(week, dict) and {"id", "name", "finished", "is_current", "deadline_time"} <= week.keys()
            for week in data["events"]
        )
        or not all(isinstance(player, dict) and "id" in player for player in data["elements"])
    ):
        return saved["catalog"] if saved is not None else {}

    catalog = {
        "events": data["events"],
        "elements": [
            {"id": player["id"], "web_name": player.get("web_name"), "now_cost": player.get("now_cost")}
            for player in data["elements"]
        ],
    }
    save_snapshot(key, {"catalog": catalog})
    return catalog


def team_gameweek(entry_id, week, catalog):
    gameweek = week["id"]
    key = f"team:snapshot:{entry_id}:{week['deadline_time']}"
    saved = saved_fpl_data(key)
    if snapshot_is_fresh(saved, TEAM_MAX_AGE):
        return saved

    timeout = int(TEAM_MAX_AGE.total_seconds())
    squad = team_feed(f"entry/{entry_id}/event/{gameweek}/picks/", timeout, "picks")
    if squad is None or not valid_lineup_picks(squad["picks"]):
        return saved

    live = team_feed(f"event/{gameweek}/live/", timeout, "elements")
    lineup = build_lineup(squad["picks"], catalog["elements"], live_player_points(live))
    history = squad.get("entry_history")
    week_points = history.get("points") if isinstance(history, dict) else None
    snapshot = {
        "lineup": lineup,
        "active_chip": squad.get("active_chip"),
        "week_points": week_points,
    }
    complete = (
        "active_chip" in squad
        and week_points is not None
        and all(player["points"] is not None and player["price"] is not None for player in lineup)
    )
    if not complete:
        return saved if saved is not None else snapshot

    return save_snapshot(key, snapshot)


def valid_lineup_picks(picks):
    return (
        valid_squad_picks(picks)
        and all(
            {"is_captain", "is_vice_captain"} <= pick.keys()
            and isinstance(pick.get("position"), int)
            and isinstance(pick.get("element_type"), int)
            for pick in picks
        )
        and {pick["position"] for pick in picks} == set(range(1, 16))
    )


def build_lineup(picks, catalog_players, points):
    players = {p["id"]: p for p in catalog_players}
    lineup = []

    for pick in sorted(picks, key=lambda p: p["position"]):
        player = players.get(pick["element"], {})
        raw = points.get(pick["element"])
        cost = player.get("now_cost")
        lineup.append({
            "name": player.get("web_name") or f'#{pick["element"]}',
            "position": pick["position"],
            "type": pick["element_type"],
            "captain": pick["is_captain"],
            "vice": pick["is_vice_captain"],
            "points": raw,
            "counted": raw * pick["multiplier"] if raw is not None else None,
            "price": f"{int(cost) / 10:.1f}" if cost is not None else None,
        })

    return lineup