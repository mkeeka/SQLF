from concurrent.futures import ThreadPoolExecutor

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils.dateparse import parse_datetime

from .fpl_analytics import (
    analytics_options,
    captaincy,
    gameweek_data,
    league_comparison_available,
    player_swings,
    weekly_transfers,
)
from .fpl_api import (
    CATALOG_PATH,
    STANDINGS_PATH,
    fetch_fpl,
    save_or_restore,
    saved_fpl_data,
)
from .fpl_ascii import ascii_bench, ascii_chip, ascii_pitch
from .fpl_statistics import league_statistics
from .fpl_team import team_catalog, team_gameweek

def home(request):
    return render(request, "core/home.html")

def fpl_team(request, entry_id):
    catalog = team_catalog()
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
        "weeks": weeks[::-1],
    }

    if weeks:
        selected = request.GET.get("gw")
        week = next((e for e in weeks if str(e["id"]) == selected), weeks[-1])
        gw = week["id"]
        context["gw"] = gw

        snapshot = team_gameweek(entry_id, week, catalog)
        if snapshot is not None:
            context["week_points"] = snapshot["week_points"]
            active_chip = snapshot["active_chip"]
            context["chips"] = [
                ascii_chip("Bench Boost", active_chip == "bboost"),
                ascii_chip("Triple Captain", active_chip == "3xc"),
                ascii_chip("Wildcard", active_chip == "wildcard"),
                ascii_chip("Free Hit", active_chip == "freehit"),
            ]
            lineup = snapshot["lineup"]

            context["pitch"] = ascii_pitch([p for p in lineup if p["position"] <= 11])
            bench = [p for p in lineup if p["position"] > 11]
            context["bench"] = ascii_bench(bench)

    return render(request, "core/fpl/team.html", context)

def fpl(request):
    with ThreadPoolExecutor(max_workers=2) as pool:
        standings = pool.submit(lambda: fetch_fpl(STANDINGS_PATH, "league", "standings"))
        schedule = pool.submit(lambda: fetch_fpl(CATALOG_PATH, "events"))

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


def fpl_statistics(request):
    context = league_statistics(request.GET.get("gw"))
    if context is None:
        return render(request, "core/fpl/statistics.html", {"unavailable": True}, status=503)

    return render(request, "core/fpl/statistics.html", context)


def fpl_analytics(request):
    template = "core/fpl/analytics.html"
    options = analytics_options()
    if options is None:
        return render(request, template, {"unavailable": True}, status=503)

    league_name, entries, weeks, names, next_deadline = options
    context = {
        "league_name": league_name,
        "entries": entries,
        "gameweeks": weeks[::-1],
        "next_deadline": next_deadline,
    }
    if not weeks or not entries:
        return render(request, template, context)

    manager = next(
        (entry for entry in entries if str(entry["entry"]) == request.GET.get("manager")),
        entries[0],
    )["entry"]
    week = next((week for week in weeks if str(week["id"]) == request.GET.get("gw")), weeks[-1])
    snapshot = gameweek_data(week, [entry["entry"] for entry in entries])
    squads, points = snapshot["squads"], snapshot["points"]
    comparison_available = league_comparison_available(snapshot, manager)
    context.update(
        manager=manager,
        gameweek=week,
        season_weeks=[event["id"] for event in weeks],
        comparison_available=comparison_available,
        transfers=weekly_transfers(
            manager, week, weeks[0]["deadline_time"], squads.get(manager), points, names,
        ),
        last_updated=snapshot["last_updated"],
        settled=snapshot["settled"],
    )
    if comparison_available:
        context["swings"], context["differentials"] = player_swings(squads, points, manager, names)
        context["captaincy"] = captaincy(squads, points, manager, names)

    return render(request, template, context)


def fpl_captaincy(request):
    options = analytics_options()
    if options is None:
        return JsonResponse({"error": "FPL is unavailable."}, status=503)

    _, entries, weeks, _, _ = options
    entry_ids = {str(entry["entry"]): entry["entry"] for entry in entries}
    manager = entry_ids.get(request.GET.get("manager"))
    week = next((week for week in weeks if str(week["id"]) == request.GET.get("gw")), None)
    if manager is None or week is None:
        return JsonResponse({"error": "Choose a league manager and a started gameweek."}, status=400)

    snapshot = gameweek_data(week, list(entry_ids.values()))
    squads, points = snapshot["squads"], snapshot["points"]
    if not league_comparison_available(snapshot, manager):
        return JsonResponse({"error": "Captaincy comparison is unavailable."}, status=503)

    return JsonResponse({"gap": captaincy(squads, points, manager, {})["delta"]})