import json
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen

from django.core.cache import caches
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime
from django.utils.html import format_html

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
    team = next((row for row in rows if row["entry"] == entry_id), {})
    context = {
        "team_name": team.get("entry_name", f"FPL team {entry_id}"),
        "manager_name": team.get("player_name"),
        "weeks": weeks,
    }

    if weeks:
        selected = request.GET.get("gw")
        week = next((e for e in weeks if str(e["id"]) == selected), weeks[-1])
        gw = week["id"]
        context["gw"] = gw

        squad = team_feed(f"entry/{entry_id}/event/{gw}/picks/", 300, "picks")
        if squad:
            context["week_points"] = squad.get("entry_history", {}).get("points")
            active_chip = squad.get("active_chip")
            context["chips"] = [
                ascii_chip("Bench Boost", active_chip == "boost"),
                ascii_chip("Triple Captain", active_chip == "3xc"),
                ascii_chip("Wildcard", active_chip == "wildcard"),
                ascii_chip("Free Hit", active_chip == "freehit"),
            ]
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
            bench = [p for p in lineup if p["position"] > 11]
            context["bench"] = ascii_bench(bench)

    summary = [context["team_name"]]

    if context.get("manager_name"):
        summary.append(context["manager_name"])

    points = context.get("week_points")
    if points is not None:
        summary.append(f"Gameweek {context['gw']} - {points} points")

    context["summary_lines"] = summary
    context["summary_dashes"] = "-" * 80

    return render(request, "core/fpl/team.html", context)

def ascii_pitch(xi):
    cell = max(16, max((len(p["name"]) for p in xi), default=0))
    width = 5 * cell + 2
    box_width = 3 * cell + 2
    edge = "+" + "-" * width + "+"
    goal = "+------+".center(width + 2)
    box = "+" + "-" * box_width + "+"

    def row(text="", in_box=False):
        if in_box:
            text = "|" + text.center(box_width) + "|"
        return "|" + text.center(width) + "|"

    def players(position, in_box=False):
        names = []
        scores = []

        for player in xi:
            if player["type"] != position:
                continue

            tag = " (C)" if player["captain"] else " (V)" if player["vice"] else ""
            points = player["counted"] if player["counted"] is not None else "-"
            price = f'£{player["price"]}m' if player["price"] is not None else "-"

            names.append(f"{player["name"]}{tag}".center(cell))
            scores.append(f"{points}pt {price}".center(cell))

        return [
            row("".join(names), in_box),
            row("".join(scores), in_box)
        ]

    return "\n".join([
        goal, edge,
        *players(1, in_box=True),
        row(box),
        row(),
        *players(2),
        row(),
        "|" + "( + )".center(width, "-") + "|",
        row(),
        *players(3),
        row(),
        row(box),
        *players(4, in_box=True),
        edge, goal,
    ])

def ascii_bench(bench):
    players = []
    for player in bench:
        points = player["points"] if player["points"] is not None else "-"
        price = f'£{player["price"]}m' if player["price"] is not None else "-"
        players.append((player["name"], f'{points}pt {price}'))

    cell = max([16] + [len(text) for player in players for text in player])
    edge = "+" + "-" * (cell * len(players)) + "+"
    lines = [edge]

    for line in zip(*players):
        lines.append("|" + "".join(text.center(cell) for text in line) + "|")

    lines.append(edge)
    return "\n".join(lines)

def ascii_chip(name, played):
    width = 16
    border = "+" + "-" * width + "+"
    status = "Selected" if played else "Unselected"

    return {
        "played": played,
        "art": format_html(
            "{}\n|<span>{}</span>|\n|<span>{}</span>|\n{}",
            border, name.center(width), status.center(width), border,
        ),
    }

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