"""Build the offline top-20 tracker and its GitHub preview with Python 3.10+."""

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

from charts import BLUE, INK, MUTED, TEAL, label
from counterfactual import GAPS
from final_ratings import draw_models
from top20 import (
    FIDE_START,
    LAST,
    REPLAY_START,
    events_for,
    monthly,
    paths,
    period_games,
    players,
    rating_lists,
    results,
)

ROOT = Path(__file__).resolve().parent
MARKER = '<script type="application/json" id="data">'


def prefixes(runs):
    """Keep only the part of a new replay that differs from the prior start."""
    compact = {"0": runs["0"]}
    for i in range(1, len(runs)):
        compact[str(i)] = {}
        for weight, series in runs[str(i)].items():
            short = []
            prior = runs[str(i - 1)][weight]
            for line, earlier in zip(series, prior, strict=True):
                # Month j of this run is month j+1 of the earlier run.
                stop = len(line)
                while stop and line[stop - 1] == earlier[stop]:
                    stop -= 1
                short.append(line[:stop])
            compact[str(i)][weight] = short
    return compact


def embed(html, dataset):
    """Keep the HTML, JS and styling editable. Only replace the data block."""
    before, rest = html.split(MARKER)
    _, after = rest.split("</script>", 1)
    packed = dict(dataset)
    packed["prefixes"] = prefixes(packed.pop("runs"))
    content = json.dumps(packed, separators=(",", ":"), ensure_ascii=False)
    safe = content.replace("<", r"\u003c")
    return f"{before}{MARKER}\n{safe}\n</script>{after}"


def build_data(start=REPLAY_START, end=LAST, *, allow_restarts=True):
    roster = players()
    sample = results()
    lists = rating_lists()
    dates = sorted(d for d in lists[roster[0].fide_id] if start <= d <= end)
    data = {"months": [d[:7] for d in dates], "players": [], "runs": {}}
    data["gapBounds"] = GAPS
    data["drawModels"] = {
        scope: {
            str(int(100 * weight)): draw_models(sample, lists, weight, scope == "peers")
            for weight in (0, 0.5)
        }
        for scope in ("all", "peers")
    }
    index = {d: i for i, d in enumerate(dates)}
    peer = {p.fide_id: i for i, p in enumerate(roster)}
    records = defaultdict(list)
    expected = defaultdict(list)
    supplemented = defaultdict(list)
    for row in monthly(roster, sample, lists, start, end):
        if row["game_source"] == "TWIC":
            supplemented[row["fide_id"]].append(dates.index(row["period"]))
        records[row["fide_id"]].append([row["wins"], row["draws"], row["losses"]])
        expected[row["fide_id"]].append(float(row["expected_points"]))
    for p in roster:
        # Compact event records for changing the endpoint offline. Keep the
        # report month and opening month distinct for events spanning lists.
        events = []
        for event in events_for(sample[p.fide_id]):
            first = event[0]
            if start < first.period <= end:
                events.append(
                    [
                        index[first.period],
                        first.start[:7],
                        first.event,
                        first.opening_rating,
                        [
                            [
                                g.opponent_rating,
                                int(g.score * 100),
                                peer.get(g.peer, -1),
                            ]
                            for g in event
                        ],
                    ]
                )
        data["players"].append(
            {
                "name": p.display,
                "id": p.fide_id,
                "events": events,
                "published": [lists[p.fide_id][d] for d in dates],
                "record": records[p.fide_id],
                "expected": expected[p.fide_id],
                "supplemented": supplemented[p.fide_id],
            }
        )
    for i, first in enumerate(dates[:-1] if allow_restarts else dates[:1]):
        games = period_games(sample, first, end)
        runs = {}
        for weight in (0, 0.5):
            simulated = paths(games, lists, first, weight)
            runs[str(int(100 * weight))] = []
            for p in roster:
                path = simulated[p.fide_id]
                value = path[first]
                series = []
                for date in dates[i:]:
                    value = path.get(date, value)
                    series.append(value)
                runs[str(int(100 * weight))].append(series)
        data["runs"][str(i)] = runs
    return data


def preview(data):
    """Small multiples for readers viewing the repository without JavaScript."""
    from html import escape

    months = data["months"]
    first, last = (
        datetime.strptime(m, "%Y-%m").strftime("%b %Y") for m in (months[0], months[-1])
    )
    width, height = 1040, 110 + 10 * 177
    ink, muted, blue, teal = "#172c36", "#52646e", "#36599d", "#00735b"
    title = "Published vs simulated Elo"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{title} for the December 2026 FIDE Open top 20</title>',
        f'<desc id="desc">One chart per player, {first} to {last}. Dashed blue is published, solid green ignores draws. Each chart has its own vertical scale. Ratings and gaps are for the last month.</desc>',
        f'<rect width="{width}" height="{height}" fill="#f4f6f6" rx="15"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def text(x, y, value, size=17, color=ink, bold=False, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    text(24, 38, title, 29, bold=True)
    text(24, 71, f"{first} – {last}  ·  Scales vary by player", 18, muted)
    out.append(
        f'<path d="M550 31h30" stroke="{blue}" stroke-width="3" stroke-dasharray="6 4"/>'
    )
    text(589, 37, "Published", 18, blue, True)
    out.append(f'<path d="M725 31h30" stroke="{teal}" stroke-width="3"/>')
    text(764, 37, "Simulated, draws ignored", 18, teal, True)
    note = (
        " · Early estimates provisional"
        if any(p["supplemented"] for p in data["players"])
        else ""
    )
    text(550, 71, f"{last} ratings and gaps{note}", 18, muted)

    for i, player in enumerate(data["players"]):
        real = player["published"]
        sim = data["runs"]["0"]["0"][i]
        diff = sim[-1] - real[-1]
        x0, y0 = 16 + 510 * (i % 2), 95 + 177 * (i // 2)
        out.append(f'<g transform="translate({x0} {y0})">')
        out.append('<rect width="498" height="164" fill="#fff" rx="10"/>')
        text(16, 29, player["name"], 18, bold=True)
        text(319, 29, f"{real[-1]:,}", 18, blue, True, "end")
        text(401, 29, f"{sim[-1]:,}", 18, teal, True, "end")
        text(480, 29, f"{diff:+d}" if diff else "0", 18, ink, True, "end")
        lo = (min(real + sim) - 4) // 10 * 10
        hi = (max(real + sim) + 13) // 10 * 10
        if hi - lo < 60:
            lo -= (60 - (hi - lo)) // 20 * 10
            hi = lo + 60

        def x(j):
            return 64 + 405 * j / (len(months) - 1)

        def y(v, top=hi, bottom=lo):
            return 48 + 81 * (top - v) / (top - bottom)

        for value, offset in ((lo, 3), (hi, 6)):
            text(55, y(value) + offset, f"{value:,}", 14, muted, False, "end")
        for value in (lo, (lo + hi) / 2, hi):
            out.append(f'<path d="M64 {y(value):.1f}h405" stroke="#e0e5e8"/>')
        for k in range(5):
            j = round(k * (len(months) - 1) / 4)
            date = datetime.strptime(months[j], "%Y-%m")
            label = date.strftime("%b ’%y" if len(months) > 12 else "%b")
            text(round(x(j)), 151, label, 14, muted, False, "middle")
        for line, color, dash in (
            (sim, teal, ""),
            (real, blue, ' stroke-dasharray="5 3"'),
        ):
            d = [f"M64 {y(line[0]):.1f}"]
            for j, value in enumerate(line[1:], 1):
                if value != line[j - 1]:
                    d.append(f"H{x(j):.1f}V{y(value):.1f}")
            d.append("H469")
            out.append(
                f'<path d="{"".join(d)}" fill="none" stroke="{color}" stroke-width="2.3"{dash}/>'
            )
            out.append(
                f'<circle cx="469" cy="{y(line[-1]):.1f}" r="3.7" fill="{color}"/>'
            )
        out.append("</g>")
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


def gap_chart(data):
    """One time and rating scale for the whole cohort, highlighting Carlsen."""
    dates = [datetime.strptime(m, "%Y-%m") for m in data["months"]]
    paths = data["runs"]["0"]["0"]
    gaps = {
        p["id"]: [s - r for s, r in zip(values, p["published"], strict=True)]
        for p, values in zip(data["players"], paths, strict=True)
    }
    magnus = gaps.pop(1503014)
    peers = [median(row) for row in zip(*gaps.values(), strict=True)]
    values = [v for line in [magnus, *gaps.values()] for v in line]
    step = next(
        t for t in (10, 20, 25, 50, 100, 200, 500) if max(values) - min(values) <= 6 * t
    )
    lo = (min(values) // step) * step
    hi = max(step, -(-max(values) // step) * step)
    left, right, top, bottom = 82, 798, 105, 395

    def x(j):
        return left + (right - left) * j / (len(dates) - 1)

    def y(n):
        return top + (hi - n) * (bottom - top) / (hi - lo)

    def diff(n):
        return f"{n:+d}".replace("-", "−") if n else "0"

    def series(line):
        commands = [f"M{left} {y(line[0]):.1f}"]
        for j, value in enumerate(line[1:], 1):
            if value != line[j - 1]:
                commands.append(f"H{x(j):.1f}V{y(value):.1f}")
        return "".join(commands) + f"H{right}"

    title = "How far does simulated Elo move from published Elo?"
    note = (
        "  ·  Early estimates provisional"
        if any(p["supplemented"] for p in data["players"])
        else ""
    )
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 452" width="1000" height="452" role="img" aria-labelledby="title desc">',
        f'<title id="title">{title}</title>',
        f'<desc id="desc">Each player starts at their own published rating in {dates[0]:%B %Y}. In {dates[-1]:%B %Y}, Carlsen’s gap is {diff(magnus[-1])} and the median gap of the other 19 is {diff(peers[-1])}.</desc>',
        '<rect width="1000" height="452" rx="15" fill="#f7f9fb"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        label(30, 40, title, 26, INK, 700),
        label(
            30,
            72,
            f"Draws ignored  ·  {dates[0]:%b %Y} to {dates[-1]:%b %Y}  ·  Gray lines show the other 19 players{note}",
            17,
            MUTED,
        ),
    ]
    for n in range(lo, hi + 1, step):
        stroke = "#84939c" if n == 0 else "#dce4e8"
        out.append(f'<path d="M{left} {y(n):.1f}H{right}" stroke="{stroke}"/>')
        out.append(label(left - 11, y(n) + 5, diff(n), 15, MUTED, 400, "end"))
    for k in range(6):
        j = round((len(dates) - 1) * k / 5)
        out.append(
            label(x(j), 427, dates[j].strftime("%b %Y"), 15, MUTED, 400, "middle")
        )
    out.append('<g fill="none" stroke-linejoin="round">')
    for line in gaps.values():
        out.append(
            f'<path d="{series(line)}" stroke="#94a5af" stroke-width="1.4" opacity=".56"/>'
        )
    out.append(
        f'<path d="{series(peers)}" stroke="{BLUE}" stroke-dasharray="7 4" stroke-width="3"/>'
    )
    out.append(f'<path d="{series(magnus)}" stroke="{TEAL}" stroke-width="3.6"/>')
    out.append("</g>")
    y_magnus = y(magnus[-1])
    y_peers = max(y(peers[-1]), y_magnus + 56)
    for value, name, color, text_y in (
        (magnus[-1], "Carlsen", TEAL, y_magnus),
        (peers[-1], "Peer median", BLUE, y_peers),
    ):
        out.append(
            f'<circle cx="{right}" cy="{y(value):.1f}" r="5" fill="{color}" stroke="#fff" stroke-width="1.5"/>'
        )
        out.append(label(right + 16, text_y - 5, name, 17, color, 700))
        out.append(label(right + 16, text_y + 22, diff(value), 25, color, 700))
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


def build(start=REPLAY_START, end=LAST):
    data = build_data(start, end)
    (ROOT / "figures" / "top20.svg").write_text(preview(data), encoding="utf-8")
    (ROOT / "figures" / "top20-gap.svg").write_text(gap_chart(data), encoding="utf-8")
    page = ROOT / "tracker.html"
    page.write_text(embed(page.read_text(encoding="utf-8"), data), encoding="utf-8")
    direct = build_data(FIDE_START, LAST, allow_restarts=False)
    if any(p["supplemented"] for p in direct["players"]):
        raise ValueError("The short replay requires individual FIDE reports throughout")
    (ROOT / "figures" / "fide.svg").write_text(preview(direct), encoding="utf-8")
    (ROOT / "figures" / "fide-gap.svg").write_text(gap_chart(direct), encoding="utf-8")


if __name__ == "__main__":
    build()
