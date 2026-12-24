from collections import Counter


def summarize_squads(entries, squads, players):
    owners = Counter(player_id for squad in squads if squads for player_id in squad)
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
        key=lambda club: (-club["points"], club["name"].casefold())
    )