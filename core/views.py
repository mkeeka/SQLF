from concurrent.futures import ThreadPoolExecutor

from django.http import HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime

from .fpl_api import (
    CATALOG_PATH,
    STANDINGS_PATH,
    fetch_fpl,
    save_or_restore,
    saved_fpl_data,
    team_feed,
)
from .fpl_ascii import ascii_bench, ascii_chip, ascii_pitch

def home(request):
    return render(request, "core/home.html")

def fpl_team(request, entry_id):
    catalog = team_feed(CATALOG_PATH, 900, "events", "elements") or {}
    weeks = [
        event for event in catalog.get("events", [])
        if event["finished"] or event["is_current"]
    ]

    league = saved_fpl_data(STANDINGS_PATH) or {}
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
        index = weeks.index(week)
        if index > 0:
            context["previous_gw"] = weeks[index - 1]["id"]
        if index + 1 < len(weeks):
            context["next_gw"] = weeks[index + 1]["id"]

        squad = team_feed(f"entry/{entry_id}/event/{gw}/picks/", 300, "picks")
        if squad:
            context["week_points"] = squad.get("entry_history", {}).get("points")
            active_chip = squad.get("active_chip")
            context["chips"] = [
                ascii_chip("Bench Boost", active_chip == "bboost"),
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

    return render(request, "core/fpl/team.html", context)

def fpl(request):
    with ThreadPoolExecutor(max_workers=2) as pool:
        standings = pool.submit(fetch_fpl, STANDINGS_PATH, "league", "standings")
        schedule = pool.submit(fetch_fpl, CATALOG_PATH, "events")

    data = save_or_restore(STANDINGS_PATH, standings.result())
    gameweeks = schedule.result()
    if gameweeks is not None:
        gameweeks = {"events": gameweeks["events"]}
    gameweeks = save_or_restore(CATALOG_PATH, gameweeks)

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