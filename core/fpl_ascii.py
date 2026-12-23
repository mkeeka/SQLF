from django.utils.html import format_html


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