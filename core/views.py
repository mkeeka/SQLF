import json
from urllib.request import urlopen

from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import render


def home(request):
    return render(request, "core/home.html")

def fpl(request):
    data = cache.get("fpl-708701")
    if data is None:
        url = "https://fantasy.premierleague.com/api/leagues-classic/708701/standings/"
        try:
            with urlopen(url, timeout=5) as response:
                data =json.load(response)
        except (OSError, ValueError) as e:
            print(repr(e))
            return HttpResponse("FPL is unavailable. Try again shortly.", status=503)
        cache.set("fpl-708701", data, 300)

    rows = data["standings"]["results"]
    for row in rows:
        row["gap"] = rows[0]["total"] - row["total"]

    return render(request, "core/fpl/standings.html", {"league": data["league"], "rows":rows})