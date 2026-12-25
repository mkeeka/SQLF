from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from .fpl_api import (
    CATALOG_PATH,
    STANDINGS_PATH,
    fetch_fpl,
    fetch_gameweek_feeds,
    fetch_league_entries,
    next_fpl_deadline,
    save_snapshot,
    saved_fpl_data,
    snapshot_is_fresh,
)


STATISTICS_CACHE_KEY = f"statistics:{STANDINGS_PATH}"
STATISTICS_OPTIONS_KEY = f"statistics_options:{STANDINGS_PATH}"
STATISTICS_MAX_AGE = timedelta(minutes=5)


def fetch_squad(entry_id, gameweek):
    data = fetch_fpl(f"entry/{entry_id}/event/{gameweek}/picks/", "picks")
    if data is None:
        return None

    squad = {pick["element"]: pick["multiplier"] for pick in data["picks"]}
    return squad if len(squad) == 15 else None


def summarize_squads(entries, squads, players):
    owners = Counter(player_id for squad in squads if squad for player_id in squad)
    teams = []

    for entry, squad in zip(entries, squads, strict=True):
        value = None
        unique = None
        if squad:
            unique = sum(owners[player_id] == 1 for player_id in squad)
            prices = [players.get(player_id, {}).get("now_cost") for player_id in squad]
            if all(price is not None for price in prices):
                value = sum(int(price) for price in prices) / 10

        teams.append({
            "entry_id": entry["entry"],
            "name": entry["entry_name"],
            "value": value,
            "unique": unique,
        })

    most_owned = [
        {
            "name": players.get(player_id, {}).get("web_name") or f"Player {player_id}",
            "owners": count,
        }
        for player_id, count in owners.items()
    ]
    most_owned.sort(key=lambda player: (-player["owners"], player["name"].casefold()))
    team_values = sorted(teams, key=lambda team: (
        team["value"] is None,
        -(team["value"] or 0),
        team["name"].casefold(),
    ))
    team_uniques = sorted(teams, key=lambda team: (
        team["unique"] is None,
        -(team["unique"] or 0),
        team["name"].casefold(),
    ))

    return {
        "most_owned": most_owned[:20],
        "team_values": team_values,
        "team_uniques": team_uniques,
        "squads_loaded": sum(squad is not None for squad in squads),
        "team_count": len(entries),
    }


def points_per_club(squads, players, clubs, points):
    if not points or not any(squads):
        return []

    totals = {club["id"]: 0 for club in clubs}

    for squad in squads:
        if squad is None:
            continue
        for player_id, multiplier in squad.items():
            club_id = players.get(player_id, {}).get("team")
            if club_id in totals:
                totals[club_id] += points.get(player_id, 0) * multiplier

    return sorted(
        ({"name": club["name"], "points": totals[club["id"]]} for club in clubs),
        key=lambda club: (-club["points"], club["name"].casefold()),
    )


def league_statistics(selected=None):
    options = statistics_options()
    if options is None:
        legacy = saved_fpl_data(STATISTICS_CACHE_KEY)
        if legacy is None or (selected is not None and str(legacy.get("gameweek", {}).get("id")) != selected):
            return None
        return legacy

    weeks = options["gameweeks"]
    context = {
        "league_name": options["league_name"],
        "gameweeks": weeks,
        "next_deadline": options.get("next_deadline"),
    }
    if not weeks:
        return context

    week = next((week for week in weeks if str(week["id"]) == selected), weeks[0])
    context["gameweek"] = week
    key = f"{STATISTICS_CACHE_KEY}:{week['deadline_time']}"
    snapshot = saved_fpl_data(key)
    if snapshot is None:
        legacy = saved_fpl_data(STATISTICS_CACHE_KEY)
        if legacy is not None and legacy.get("gameweek", {}).get("deadline_time") == week["deadline_time"]:
            snapshot = legacy
    if snapshot_is_fresh(snapshot, STATISTICS_MAX_AGE):
        return {**snapshot, **context}

    tables, complete = fetch_gameweek_statistics(week, options)
    if complete:
        snapshot = save_snapshot(key, tables)
    return {**(tables if snapshot is None else snapshot), **context}


def statistics_options():
    saved = saved_fpl_data(STATISTICS_OPTIONS_KEY)
    if saved is not None and "next_deadline" in saved["options"] and snapshot_is_fresh(saved, STATISTICS_MAX_AGE):
        return saved["options"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        league_request = pool.submit(fetch_league_entries)
        catalog_request = pool.submit(lambda: fetch_fpl(CATALOG_PATH, "events", "elements", "teams"))
        league = league_request.result()
        catalog = catalog_request.result()

    if league is None or catalog is None:
        return saved["options"] if saved is not None else None

    league_name, entries = league
    options = {
        "league_name": league_name,
        "entries": entries,
        "next_deadline": next_fpl_deadline(catalog["events"]),
        "gameweeks": sorted(
            (week for week in catalog["events"] if week["finished"] or week["is_current"]),
            key=lambda week: week["id"],
            reverse=True
        ),
        "players": {
            player["id"]: {
                "web_name": player.get("web_name"),
                "now_cost": player.get("now_cost"),
                "team": player.get("team"),
            }
            for player in catalog["elements"]
        },
        "clubs": [{"id": club["id"], "name": club["name"]} for club in catalog["teams"]],
    }
    save_snapshot(STATISTICS_OPTIONS_KEY, {"options": options})
    return options


def fetch_gameweek_statistics(week, options):
    entries = options["entries"]
    players = options["players"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        squads, live = fetch_gameweek_feeds(pool, week["id"], (entry["entry"] for entry in entries), fetch_squad)
    points = {
        player["id"]: player["stats"]["total_points"] for player in live["elements"]
    } if live is not None else {}
    summary = summarize_squads(entries, squads, players)
    complete = (
        live is not None
        and summary["squads_loaded"] == summary["team_count"]
        and all(team["value"] is not None for team in summary["team_values"])
        and all(squad.keys() <= points.keys() for squad in squads if squad is not None)
    )
    return {
        **summary,
        "club_points": points_per_club(squads, players, options["clubs"], points),
    }, complete