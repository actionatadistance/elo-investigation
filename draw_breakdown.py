"""Locate the published draw forecast's advantage within the same test games."""

import argparse
import csv
import math
import sys
from collections import defaultdict
from statistics import mean

from compare import band_name, sample
from draws import GAP_RANGES, broadcast_losses, elite_forecasts, elite_split
from forecast import band, split
from paired_forecasts import meetings
from top20 import players


def gap_group(g):
    if g.published_gap >= 50:
        return "50 or more"
    if g.simulated_gap < g.published_gap:
        return "Under 50, simulation narrowed"
    return "Under 50, same or wider"


def total(rows):
    return math.fsum(r.advantage for r in rows)


def show(label, rows):
    drawn = [r for r in rows if r.game.score_white == 0.5]
    gain, draw_gain = total(rows), total(drawn)
    print(
        f"{label:46} {len(rows):3} {len(drawn):3} "
        f"{mean(r.published for r in rows):7.2%} {mean(r.simulated for r in rows):7.2%} "
        f"{draw_gain:+9.5f} {gain - draw_gain:+9.5f} "
        f"{gain:+9.5f} {gain / len(rows):+10.6f}"
    )


def group_rows(rows, keys):
    """Group once per key. Only the player view includes both sides of each game."""
    groups = defaultdict(list)
    for row in rows:
        for key in keys(row.game):
            groups[key].append(row)
    return groups


def breakdown(rows, names):
    gain = total(rows)
    print(
        f"Lowest draw probabilities  published {min(r.published for r in rows):.2%}  simulated {min(r.simulated for r in rows):.2%}"
    )
    print(
        "Positive differences favor published. The last four columns are Brier differences."
    )
    print(
        f"{'Group':46}   N   D  Pub draw Sim draw     Draws   Decided     Total       Mean"
    )
    show("All games", rows)
    for title, key in (
        ("Published gap", lambda g: [gap_group(g)]),
        (
            "Change in gap",
            lambda g: [
                "Narrower" if g.simulated_gap < g.published_gap else "Same or wider"
            ],
        ),
        ("Outcome", lambda g: ["Draw" if g.score_white == 0.5 else "Decisive"]),
        ("Players (overlapping)", lambda g: [names[p] for p in g.pair]),
        ("Event IDs", lambda g: [g.event_id]),
        ("Pairs", lambda g: [" / ".join(names[p] for p in g.pair)]),
    ):
        groups = group_rows(rows, key)
        print(f"\n{title}")
        for label, group in sorted(groups.items(), key=lambda item: -total(item[1])):
            show(label, group)
        omitted = [
            (gain - total(group)) / (len(rows) - len(group))
            for group in groups.values()
            if len(group) < len(rows)
        ]
        if omitted:
            print(
                f"Mean after dropping one group ranges from {min(omitted):+.6f} to {max(omitted):+.6f}"
            )


def year_check(games):
    print("\nAnnual fits, using reports through each January list")
    pooled = []
    for year in range(2022, 2027):
        train, test = elite_split(games, year)
        rows = elite_forecasts(train, test)
        pooled.extend(rows)
        show(f"{year} ({len(train)} earlier games)", rows)
        show(
            "  Under 50, simulation narrowed",
            [r for r in rows if r.game.simulated_gap < r.game.published_gap < 50],
        )
    show("Pooled annual tests", pooled)
    show("Pooled from 2023", [r for r in pooled if r.game.event_start >= "2023-01-01"])


def point_check(games):
    print("\nEarlier points test on drawn games, counting each game once")
    draws = [g for g in games if g.score_white == 0.5]
    either = [g for g in draws if {1503014, 2020009}.intersection(g.pair)]
    for label, group in [("All draws", draws), ("Carlsen or Caruana", either)]:
        gain = math.fsum(g.simulated_loss - g.published_loss for g in group)
        print(
            f"{label:25} {len(group)} draws, total squared point error saved {gain:.4f}"
        )


def broadcast_check():
    """The broader tournament comparison uses the training draw rate as baseline."""
    training, test = split(list(sample("broadcasts")))
    losses, _ = broadcast_losses(training, test)
    gains = [r.constant - r.combined for r in losses]
    overall = math.fsum(gains)
    print("\nBroadcasts, combined model compared with the training draw rate")
    by_band, by_gap = defaultdict(list), defaultdict(list)
    for g, value in zip(test, gains, strict=True):
        by_band[band_name("broadcasts", band(g))].append(value)
        for lo, hi in GAP_RANGES:
            if lo <= g.gap <= hi:
                by_gap[(lo, hi)].append(value)
                break
    for groups in (by_band, by_gap):
        for label, values in sorted(groups.items()):
            print(
                f"{label!s:13} {len(values):6,} games  {mean(values):+.6f} per game  {math.fsum(values) / overall:.2%} of total gain"
            )


def write_games(rows, names, output):
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "event_id",
            "event_start",
            "white",
            "black",
            "score_white",
            "published_gap",
            "simulated_gap",
            "published_p_draw",
            "simulated_p_draw",
            "published_brier",
            "simulated_brier",
            "published_advantage",
        ]
    )
    for r in sorted(rows, key=lambda r: -r.advantage):
        g = r.game
        loss = r.losses()
        writer.writerow(
            [
                g.event_id,
                g.event_start,
                names[g.white_id],
                names[g.black_id],
                g.score_white,
                g.published_gap,
                g.simulated_gap,
                *[
                    f"{v:.12f}"
                    for v in (
                        r.published,
                        r.simulated,
                        loss.published,
                        loss.simulated,
                        r.advantage,
                    )
                ],
            ]
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--games", action="store_true", help="Export the 2026 forecasts as CSV"
    )
    args = parser.parse_args()
    games = list(meetings())
    names = {p.fide_id: p.display for p in players()}
    rows = elite_forecasts(*elite_split(games))
    if args.games:
        write_games(rows, names, sys.stdout)
    else:
        breakdown(rows, names)
        year_check(games)
        point_check(games)
        broadcast_check()


if __name__ == "__main__":
    main()
