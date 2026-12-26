"""Build the offline top-20 tracker and its GitHub preview with Python 3.10+."""

import json
from collections import defaultdict
from pathlib import Path

from top20 import (
    LAST,
    REPLAY_START,
    monthly,
    paths,
    period_games,
    players,
    rating_lists,
    results,
)

ROOT = Path(__file__).resolve().parent
MARKER = '<script type="application/json" id="data">'


def embed(html, dataset):
    """Keep the HTML, JS and styling editable. Only replace the data block."""
    before, rest = html.split(MARKER)
    _, after = rest.split("</script>", 1)
    content = json.dumps(dataset, separators=(",", ":"), ensure_ascii=False)
    safe = content.replace("<", r"\u003c")
    return f"{before}{MARKER}\n{safe}\n</script>{after}"


def build_data(start=REPLAY_START, end=LAST):
    roster = players()
    sample = results()
    lists = rating_lists()
    dates = sorted(d for d in lists[roster[0].fide_id] if start <= d <= end)
    data = {"months": [d[:7] for d in dates], "players": [], "runs": {}}
    records = defaultdict(list)
    for row in monthly(roster, sample, lists, start, end):
        records[row["fide_id"]].append([row["wins"], row["draws"], row["losses"]])
    for p in roster:
        data["players"].append(
            {
                "name": p.display,
                "id": p.fide_id,
                "published": [lists[p.fide_id][d] for d in dates],
                "record": records[p.fide_id],
            }
        )
    for i, first in enumerate(dates[:-1]):
        if i and first[5:7] != "01":
            continue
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
    from datetime import datetime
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
    text(550, 71, f"Ratings and gaps shown for {last}", 18, muted)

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
            label = date.strftime(
                "%Y" if len(months) > 48 else "%b %y" if len(months) > 12 else "%b"
            )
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


def build(start=REPLAY_START, end=LAST):
    data = build_data(start, end)
    (ROOT / "figures" / "top20.svg").write_text(preview(data), encoding="utf-8")
    page = ROOT / "tracker.html"
    page.write_text(embed(page.read_text(encoding="utf-8"), data), encoding="utf-8")


if __name__ == "__main__":
    build()
