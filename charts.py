"""Generate the two standalone, accessible figures in the project README."""

from datetime import date
from pathlib import Path

from compare import band_name, groups, standardized, strata
from counterfactual import load_sample, published_ratings, replay

CHARTS = Path(__file__).resolve().parent / "figures"
INK = "#162b42"
MUTED = "#465e74"
TEAL = "#007563"
CORAL = "#b4462c"
BLUE = "#365da0"


def label(x, y, value, size=17, color=INK, weight=400, anchor="start"):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{value}</text>'
    )


def write(name, title, description, elements):
    body = "\n".join(elements)
    (CHARTS / f"{name}.svg").write_text(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 430" width="1000" height="430" role="img" aria-labelledby="title desc">
<title id="title">{title}</title>
<desc id="desc">{description}</desc>
<rect width="1000" height="430" rx="14" fill="#f7f9fb"/>
<g font-family="Arial, Helvetica, sans-serif">
{label(32, 43, title, 25, INK, 700)}
{body}
</g>
</svg>
""",
        encoding="utf-8",
    )


def x(period):
    month = (int(period[:4]) - 2016) * 12 + int(period[5:7]) - 1
    return 94 + 674 * month / 131


def y(rating):
    return 377 - (rating - 2800) * 1.03


def timeline():
    games = load_sample()
    no_draws = replay(games, 0)
    paths = [
        (no_draws, TEAL, "Ignore draws"),
        (replay(games, 0.5), CORAL, "Half weight"),
        (published_ratings(), BLUE, "Published"),
    ]
    items = [
        label(
            32,
            72,
            "512 games  ·  January 2016 to December 2026  ·  Opponent ratings held fixed",
            17,
            MUTED,
        )
    ]
    for rating in range(2800, 3051, 50):
        items.extend(
            [
                label(80, y(rating) + 5, f"{rating:,}", 16, MUTED, anchor="end"),
                f'<path d="M94 {y(rating):.1f} H768" stroke="#d6dfe7"/>',
            ]
        )
    for year in range(2016, 2027, 2):
        items.append(label(x(f"{year}-01-01"), 410, year, 16, MUTED, anchor="middle"))
    for path, color, legend in paths:
        last = path[max(path)]
        commands = [f"M94 {y(next(iter(path.values()))):.1f}"]
        commands.extend(
            f"H{x(date):.1f} V{y(value):.1f}" for date, value in path.items()
        )
        items.extend(
            [
                f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>',
                f'<circle cx="768" cy="{y(last):.1f}" r="5" fill="{color}"/>',
                label(785, y(last) + 6, f"{last:,}", 19, color, 700),
                label(845, y(last) + 6, legend, 17, color),
            ]
        )
    peak = max(no_draws, key=no_draws.get)
    px, py = x(peak), y(no_draws[peak])
    items.extend(
        [
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{TEAL}"/>',
            label(
                px,
                py - 29,
                f"{no_draws[peak]:,} peak  ·  {date.fromisoformat(peak):%b %Y}",
                16,
                TEAL,
                700,
                "middle",
            ),
        ]
    )
    write(
        "carlsen",
        "Carlsen’s rating under different draw weights",
        "The published rating ends at 2,804. Giving draws half the influence gives 2,848. Ignoring draws gives 2,963.",
        items,
    )


def comparison():
    data = groups("broadcasts", 75, 124)
    items = [
        label(
            32,
            72,
            "Results for the favorite, giving every rating gap from 75 to 124 equal weight for each color.",
            17,
            MUTED,
        ),
        label(32, 118, "Opponent", 16, MUTED, 700),
        label(175, 118, "Win", 16, TEAL, 700),
        label(379, 118, "Draw", 16, MUTED, 700),
        label(644, 118, "Loss", 16, CORAL, 700),
        label(778, 118, "Points", 16, MUTED, 700, "middle"),
        label(902, 118, "Won if decisive", 16, MUTED, 700, "middle"),
    ]
    for i, (band, games) in enumerate(data.items()):
        stats = standardized(strata(games))
        win = stats.points - stats.draws / 2
        loss = 1 - win - stats.draws
        top = 132 + 53 * i
        items.append(
            label(
                32,
                top + 16,
                band_name("broadcasts", band).replace("-", "–"),
                18,
                INK,
                700,
            )
        )
        items.append(label(32, top + 36, f"{len(games):,} games", 14, MUTED))
        left = 161
        for part, fill, text in [
            (win, TEAL, "white"),
            (stats.draws, "#dce5ee", INK),
            (loss, CORAL, "white"),
        ]:
            width = 548 * part
            items.extend(
                [
                    f'<rect x="{left:.1f}" y="{top}" width="{width:.1f}" height="40" fill="{fill}"/>',
                    label(
                        left + width / 2,
                        top + 26,
                        f"{part:.1%}",
                        16,
                        text,
                        700,
                        "middle",
                    ),
                ]
            )
            left += width
        items.extend(
            [
                label(778, top + 26, f"{stats.points:.1%}", 19, INK, 700, "middle"),
                label(902, top + 26, f"{stats.decisive:.1%}", 19, INK, 700, "middle"),
            ]
        )
    items.append(
        label(
            32,
            409,
            f"{sum(map(len, data.values())):,} games  ·  Lichess broadcasts (CC BY-SA 4.0) and FIDE standard rating lists  ·  2024–26",
            15,
            MUTED,
        )
    )
    write(
        "comparison",
        "What a 100-point advantage looks like at different levels",
        "Draw rates rise from 37.5% to 56.4%. The favorite’s share of decisive games rises from 66.6% to 74.1%, while point share stays near 60%.",
        items,
    )


if __name__ == "__main__":
    CHARTS.mkdir(exist_ok=True)
    timeline()
    comparison()
