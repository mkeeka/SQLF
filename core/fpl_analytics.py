from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from statistics import mean

from .fpl_api import (
    CATALOG_PATH,
    STANDINGS_PATH,
    fetch_fpl,
    fetch_gameweek_feeds,
    fetch_league_entries,
    live_player_points,
    next_fpl_deadline,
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
    saved_options = (*saved["options"], saved.get("next_deadline")) if saved is not None else None
    if saved is not None and "next_deadline" in saved and snapshot_is_fresh(saved, LIVE_MAX_AGE):
        return saved_options

    with ThreadPoolExecutor(max_workers=2) as pool:
        league_request = pool.submit(fetch_league_entries)
        catalog = team_feed(CATALOG_PATH, 900, "events", "elements")
        league = league_request.result()

    if league is None or catalog is None:
        return saved_options

    league_name, entries = league
    weeks = [
        week for week in catalog["events"]
        if week["is_current"] or week["finished"]
    ]
    names = {player["id"]: player["web_name"] for player in catalog["elements"]}
    options = league_name, entries, weeks, names
    deadline = next_fpl_deadline(catalog["events"])
    save_snapshot(key, {"options": options, "next_deadline": deadline})
    return *options, deadline


def fetch_picks(entry_id, gameweek):
    data = fetch_fpl(f"entry/{entry_id}/event/{gameweek}/picks/", "picks", "entry_history")
    if data is None:
        return None
    picks, history = data["picks"], data["entry_history"]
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


def player_swings(squads, points, selected_id, names):
    contributions = Counter()
    ownership = Counter()
    selected = {}
    for entry_id, squad in squads.items():
        for pick in squad["picks"]:
            player_id = pick["element"]
            scored = points[player_id] * pick["multiplier"]
            ownership[player_id] += 1
            if entry_id == selected_id:
                selected[player_id] = scored
            else:
                contributions[player_id] += scored

    swings = []
    rival_count = len(squads) - 1
    for player_id in ownership:
        own = selected.get(player_id, 0)
        average = contributions[player_id] / rival_count
        swings.append({
            "name": names.get(player_id, f"Player {player_id}"),
            "own": own,
            "average": average,
            "delta": round(own - average, 1),
        })

    gains = sorted(
        (row for row in swings if row["delta"] > 0),
        key=lambda row: (-row["delta"], row["name"]),
    )
    losses = sorted(
        (row for row in swings if row["delta"] < 0),
        key=lambda row: (row["delta"], row["name"]),
    )
    differentials = [
        {"name": names.get(player_id, f"Player {player_id}"), "points": scored}
        for player_id, scored in selected.items()
        if ownership[player_id] == 1 and scored > 0
    ]
    differentials.sort(key=lambda row: (-row["points"], row["name"]))
    return gains[:5] + losses[:5], differentials


def captaincy(squads, points, selected_id, names):
    bonuses = {}
    captains = []
    for entry_id, squad in squads.items():
        bonus = 0
        for pick in squad["picks"]:
            copies = pick["multiplier"] - 1
            if copies > 0:
                player_id = pick["element"]
                bonus += points[player_id] * copies
                if entry_id == selected_id:
                    captains.append(names.get(player_id, f"Player {player_id}"))
        bonuses[entry_id] = bonus

    own = bonuses.pop(selected_id)
    average = mean(bonuses.values())
    return {
        "captain": ", ".join(captains),
        "own": own,
        "average": average,
        "delta": own - average,
    }


def weekly_transfers(entry_id, week, season, squad, points, names):
    if squad is None:
        return {"message": "Transfer details are unavailable for this gameweek."}
    if squad.get("active_chip") == "freehit":
        return {"message": "Free Hit was played. This comparison covers permanent transfers."}

    history = squad["entry_history"]
    if history["event_transfers"] == 0:
        return {"message": "No transfers this gameweek."}

    moves = cached_transfers(entry_id, week, season, history["event_transfers"])
    if moves is None:
        return {"message": "FPL did not return the full transfer history for this gameweek."}

    rows = []
    for move in moves:
        bought, sold = move["element_in"], move["element_out"]
        rows.append({
            "bought": names.get(bought, f"Player {bought}"),
            "sold": names.get(sold, f"Player {sold}"),
            "delta": points[bought] - points[sold] if bought in points and sold in points else None,
        })

    hit = history["event_transfers_cost"]
    net = None
    if all(row["delta"] is not None for row in rows):
        net = sum(row["delta"] for row in rows) - hit
    return {"rows": rows, "hit": hit, "net": net}


def cached_transfers(entry_id, week, season, expected_count):
    key = f"analytics:transfers:{season}:{entry_id}"
    saved = saved_fpl_data(key)
    gameweek = week["id"]
    max_age = SETTLED_MAX_AGE if week.get("data_checked") else LIVE_MAX_AGE
    previous = saved["moves"].get(gameweek, []) if saved is not None else []
    if len(previous) == expected_count and snapshot_is_fresh(saved, max_age):
        return previous

    transfers = fetch_fpl(f"entry/{entry_id}/transfers/", expected_type=list)
    if transfers is not None:
        moves = {}
        for move in transfers:
            if isinstance(move, dict) and {"event", "element_in", "element_out"} <= move.keys():
                moves.setdefault(move["event"], []).append({
                    "element_in": move["element_in"],
                    "element_out": move["element_out"],
                })

        current = moves.get(gameweek, [])
        if len(current) == expected_count:
            # Keep previously fetched weeks if the refreshed feed has fewer moves for them.
            if saved is not None:
                for event, event_moves in saved["moves"].items():
                    if len(moves.get(event, [])) < len(event_moves):
                        moves[event] = event_moves
            save_snapshot(key, {"moves": moves})
            return current

    return previous if len(previous) == expected_count else None


def squads_have_points(squads, points):
    return all(
        squad is not None and all(pick["element"] in points for pick in squad["picks"])
        for squad in squads.values()
    )


def league_comparison_available(snapshot, manager):
    squads = snapshot["squads"]
    return snapshot["last_updated"] is not None and manager in squads and len(squads) > 1