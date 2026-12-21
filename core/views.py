import json
from urllib.request import urlopen

from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime


def home(request):
    return render(request, "core/home.html")

def fpl(request):
    data = cache.get("fpl-708701")
    if data is None:
        url = "https://fantasy.premierleague.com/api/leagues-classic/708701/standings/"
        try:
            with urlopen(url, timeout=5) as response:
                data =json.load(response)
        except (OSError, ValueError):
            return HttpResponse("FPL is unavailable. Try again shortly.", status=503)
        cache.set("fpl-708701", data, 300)

    rows = data["standings"]["results"]
    for row in rows:
        row["gap"] = rows[0]["total"] - row["total"]
        last_rank = row.get("last_rank") or row["rank"]
        row["movement"] = last_rank - row["rank"]

    events = cache.get("fpl-events")
    if events is None:
        events_url = "https://fantasy.premierleague.com/api/bootstrap-static/"
        try:
            with urlopen(events_url, timeout=5) as response:
                events = json.load(response)["events"]
        except (OSError, ValueError, KeyError):
            events = []
        else:
            cache.set("fpl-events", events, 900)

    current = next((event for event in events if event["is_current"]), {})
    upcoming = next((event for event in events if event["is_next"]), {})

    context = {
        "league": data["league"],
        "rows": rows,
        "last_updated": parse_datetime(data.get("last_updated_data") or ""),
        "current_gameweek": current.get("name"),
        "next_deadline": parse_datetime(upcoming.get("deadline_time") or ""),
    }
    return render(request, "core/fpl/standings.html", context)