import json
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from unicodedata import normalize

from django.core.cache import caches
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime

def home(request):
    return render(request, "core/home.html")

def team_feed(path, ttl, *fields):
    cache = caches["default"]
    key = f"team:{path}"
    data = cache.get(key)
    if data is None:
        data = fetch_fpl(path, *fields)
        if data is not None:
            cache.set(key, data, ttl)
    return data

def fpl_team(request, entry_id):
    catalog = team_feed("bootstrap-static/", 900, "events", "elements") or {}
    weeks = [
        event for event in catalog.get("events", [])
        if event["finished"] or event["is_current"]
    ]

    league = caches["fpl_backup"].get("leagues-classic/708701/standings/") or {}
    rows = league.get("standings", {}).get("results", [])
    team_name = next(
        (row["entry_name"] for row in rows if row["entry"] == entry_id),
        f"FPL team {entry_id}",
    )
    context = {"team_name": team_name, "weeks": weeks}

    if weeks:
        selected = request.GET.get("gw")
        week = next((e for e in weeks if str(e["id"]) == selected), weeks[-1])
        gw = week["id"]
        context["gw"] = gw

        squad = team_feed(f"entry/{entry_id}/event/{gw}/picks/", 300, "picks")
        if squad:
            live = team_feed(f"event/{gw}/live/", 300, "elements") or {}
            points = {p["id"]: p["stats"]["total_points"] for p in live.get("elements", [])}
            players = {p["id"]: p for p in catalog["elements"]}
            lineup = []

            for pick in sorted(squad["picks"], key=lambda p: p["position"]):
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

            context["pitch"] = ascii_pitch([p for p in lineup if p["position"] <= 11])
            context["bench"] = [p for p in lineup if p["position"] > 11]

    return render(request, "core/fpl/team.html", context)

def ascii_pitch(xi):
    width = 62
    edge = "+" + "-" * width + "+"
    goal = "+------+".strip().center(width + 2)
    box = "+-------------------+"

    def row(text="", in_box=False):
        if in_box:
            text = "|" + text.center(20) + "|"
        return "|" + text.center(width) + "|"

    def players(position, in_box=False):
        names = []
        scores = []

        for player in xi:
            if player["type"] != position:
                continue

            tag = " (C)" if player["captain"] else " (V)" if player["vice"] else ""
            name = player["name"][:12 - len(tag)] + tag
            points = player["counted"] if player["counted"] is not None else "-"
            price = f'£{player["price"]}m' if player["price"] is not None else "-"

            names.append(name.center(12))
            scores.append(f"{points}pt {price}".center(12))

        return [
            row("".join(names), in_box),
            row("".join(scores), in_box)
        ]

    return "\n".join([
        goal, edge,
        row(in_box=True), row(box), row(),
        *players(4), row(),
        *players(3), row(),
        "|" + "( + )".center(width, "-") + "|",
        row(), *players(2), row(),
        row(box), *players(1, in_box=True),
        edge, goal,
    ])

def fetch_fpl(path, *fields):
    url = f"https://fantasy.premierleague.com/api/{path}"
    try:
        with urlopen(url, timeout=5) as response:
            data = json.load(response)
    except (OSError, ValueError):
        return None

    if isinstance(data, dict) and all(field in data for field in fields):
        return data
    return None

def save_or_restore(path, data):
    backup = caches["fpl_backup"]
    if data is None:
        return backup.get(path)

    backup.set(path, data, timeout=None)
    return data

def fpl(request):
    standings_path = "leagues-classic/708701/standings/"
    gameweeks_path = "bootstrap-static/"

    with ThreadPoolExecutor(max_workers=2) as pool:
        standings = pool.submit(fetch_fpl, standings_path, "league", "standings")
        schedule = pool.submit(fetch_fpl, gameweeks_path, "events")

    data = save_or_restore(standings_path, standings.result())
    gameweeks = save_or_restore(gameweeks_path, schedule.result())

    if data is None:
        return HttpResponse("FPL is unavailable. Try again shortly.", status=503)

    rows = data["standings"]["results"]
    for row in rows:
        row["gap"] = rows[0]["total"] - row["total"]
        last_rank = row.get("last_rank") or row["rank"]
        row["movement"] = last_rank - row["rank"]

    events = gameweeks["events"] if gameweeks else []

    current = next((event for event in events if event["is_current"]), {})
    upcoming = next((event for event in events if event["is_next"]), {})

    context = {
        "league": data["league"],
        "rows": rows,
        "last_updated": parse_datetime(data.get("last_updated_data") or ""),
        "current_gameweek": current.get("name"),
        "gameweek_number": current.get("id"),
        "next_deadline": parse_datetime(upcoming.get("deadline_time") or ""),
    }
    return render(request, "core/fpl/standings.html", context)