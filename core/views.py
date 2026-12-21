import json
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen

from django.core.cache import caches
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime


def home(request):
    return render(request, "core/home.html")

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