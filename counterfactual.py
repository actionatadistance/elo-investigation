"""Replay Magnus Carlsen's standard ratings with a different weight for draws."""

import argparse
import csv
import math
import re
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from decimal import ROUND_HALF_DOWN, ROUND_HALF_UP, Decimal
from itertools import groupby
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
START = "2016-01-01"
INITIAL_RATING = 2844

# Upper bounds on the absolute rating gap for 50 through 99 percent in table 8.1.2.
# https://handbook.fide.com/chapter/B022024
# fmt: off
GAPS = (
    3, 10, 17, 25, 32, 39, 46, 53, 61, 68, 76, 83, 91, 98, 106, 113, 121,
    129, 137, 145, 153, 162, 170, 179, 188, 197, 206, 215, 225, 235, 245,
    256, 267, 278, 290, 302, 315, 328, 344, 357, 374, 391, 411, 432, 456,
    484, 517, 559, 619, 735,
)
# fmt: on


def expected_percent(gap):
    edge = bisect_left(GAPS, abs(gap))
    return 50 + edge if gap >= 0 else 50 - edge


def performance(results, draw_weight=1.0):
    """Fit one Elo to (opponent rating, score) pairs, with no rating-gap cap."""
    if not 0 <= draw_weight <= 1:
        raise ValueError("Draw weight must be between 0 and 1")
    weights = Counter()
    scores = Counter()
    for rating, score in results:
        if score not in (0, 0.5, 1):
            raise ValueError("Scores must be 0, 0.5 or 1")
        weight = draw_weight if score == 0.5 else 1
        if weight:
            weights[rating] += weight
            scores[score] += 1
    if not weights:
        return None
    points = scores[1] + scores[0.5] * draw_weight / 2
    missed = scores[0] + scores[0.5] * draw_weight / 2
    if points == 0 or missed == 0:
        return math.inf if points else -math.inf

    # Against identical opposition the solution is exactly R_opp + offset.
    # For mixed opposition, min and max R_opp give bounds on the root.
    offset = 400 * math.log10(points / missed)
    lo, hi = min(weights) + offset, max(weights) + offset
    for _ in range(45):
        mid = (lo + hi) / 2
        expected = math.fsum(
            n / (1 + 10 ** ((opponent - mid) / 400)) for opponent, n in weights.items()
        )
        if expected < points:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@dataclass(frozen=True)
class Game:
    period: str
    event: str
    start: str
    opponent_rating: int
    score: float
    k: int = 10
    # An event may have begun before the replay's first rating list.
    opening_rating: int | None = None


def rows(filename):
    with (DATA / filename).open(newline="", encoding="utf-8") as source:
        yield from csv.DictReader(source)


def game_records():
    """Use the published opponent ratings for both filtering and replay."""
    restored = {
        (g["event_id"], g["opponent"]): int(g["opponent_rating"])
        for g in rows("uncapped.csv")
    }
    for name in ("carlsen.csv", "carlsen_2026.csv"):
        for g in rows(name):
            opponent = int(g["opponent_rating_used"])
            if g["capped"] == "1":
                opponent = restored[g["event_id"], g["opponent"]]
            yield g | {"opponent_rating": opponent}


def load_sample():
    return [
        Game(
            g["period"],
            g["event_id"],
            g["event_start"],
            g["opponent_rating"],
            float(g["score"]),
        )
        for g in game_records()
    ]


def published_ratings():
    return {
        START: INITIAL_RATING,
        **{g["period"]: int(g["published"]) for g in rows("published.csv")},
    }


def as_of(history, date):
    """Last list published by the event start, skipping inactive months."""
    return history[max(d for d in history if d <= date)]


def event_expectations(event, rating):
    """Expected scores in hundredths, in game order, with the event's cap rule."""
    if not event:
        return []
    start = event[0].start
    # From Jan 2022 to Feb 2024 only the largest gap qualified for a cap.
    # From Oct 2025 there is no cap for players rated at least 2650.
    one_cap = "2022-01-01" <= start < "2024-03-01"
    largest = max(
        range(len(event)), key=lambda i: abs(rating - event[i].opponent_rating)
    )
    expected = []
    for i, game in enumerate(event):
        gap = rating - game.opponent_rating
        if (start < "2025-10-01" or rating < 2650) and (not one_cap or i == largest):
            gap = min(400, max(-400, gap))
        expected.append(expected_percent(gap))
    return expected


def event_change(event, rating, draw_weight):
    """Unrounded change using the tournament-start rating and recorded K."""
    if draw_weight == 0:
        event = [g for g in event if g.score != 0.5]
    change = Decimal(0)
    for game, expected in zip(event, event_expectations(event, rating), strict=True):
        error = int(game.score * 100) - expected
        weight = draw_weight if game.score == 0.5 else 1
        change += Decimal(error) * game.k * weight / 100
    return change


def rounded_change(period, delta):
    """Reproduce the list convention at exact half-points. See data/README.md."""
    # Before the September 2018 list, -1.50 took a player from 2843 to 2842.
    # Later lists put negative ties away from zero, so -1.50 becomes -2.
    mode = ROUND_HALF_DOWN if delta < 0 and period < "2018-09-01" else ROUND_HALF_UP
    return int(delta.quantize(Decimal(1), rounding=mode))


def event_rating(history, first, start):
    """Use the rating in force when the event opened, including before a reset."""
    if first.start >= start:
        return as_of(history, first.start)
    if first.opening_rating is None:
        raise ValueError(f"Missing pre-replay rating for {first.event}")
    return first.opening_rating


def replay(games, draw_weight, start=START, *, initial_rating=None):
    """Keep opponents fixed. Update one player's rating after each rating period."""
    weight = Decimal(str(draw_weight))
    if not weight.is_finite() or not 0 <= weight <= 1:
        raise ValueError("Draw weight must be between 0 and 1")
    current = (
        as_of(published_ratings(), start) if initial_rating is None else initial_rating
    )
    history = {start: current}
    ordered = sorted(games, key=lambda g: (g.period, g.event))
    for period, month in groupby(ordered, key=lambda g: g.period):
        delta = Decimal(0)
        for _, group in groupby(month, key=lambda g: g.event):
            event = list(group)
            delta += event_change(event, event_rating(history, event[0], start), weight)
        current += rounded_change(period, delta)
        history[period] = current
    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--start-year",
        type=int,
        default=2016,
        help="Start on the January list of this year",
    )
    parser.add_argument(
        "--through", default="2026-12", help="Last rating list, YYYY-MM"
    )
    parser.add_argument(
        "--history", action="store_true", help="Emit the monthly history as CSV"
    )
    parser.add_argument(
        "--draw-weight",
        type=float,
        default=0,
        help="Weight from 0 (ignore) to 1 (normal)",
    )
    args = parser.parse_args()
    if not 0 <= args.draw_weight <= 1:
        parser.error("--draw-weight must be between 0 and 1")
    if (
        not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.through)
        or not "2016-03" <= args.through <= "2026-12"
    ):
        parser.error("choose a rating list from 2016-03 to 2026-12")
    if not 2016 <= args.start_year <= 2026:
        parser.error("choose a start year from 2016 to 2026")
    start = f"{args.start_year}-01-01"
    games = [
        g for g in load_sample() if start <= g.start and g.period[:7] <= args.through
    ]
    if not games:
        parser.error("no games in this range")
    published = published_ratings()
    path = replay(games, args.draw_weight, start)
    if args.history:
        print("period,published,simulated,difference")
        for period, rating in path.items():
            actual = as_of(published, period)
            print(f"{period},{actual},{rating},{rating - actual}")
        return

    last = max(path)
    peak = max(path, key=path.get)
    score = Counter(g.score for g in games)
    print(
        f"Carlsen, {start[:7]} through {args.through}   |   {len(games)} games   |   {score[1]} W  {score[0.5]} D  {score[0]} L"
    )
    print(f"Draw weight {args.draw_weight:.2%}   |   Starting Elo {path[start]}")
    print(
        f"Published {published[last]}   |   Simulated {path[last]} ({path[last] - published[last]:+d})   |   Peak {path[peak]} in {peak[:7]}"
    )
    pairs = [(g.opponent_rating, g.score) for g in games]
    print(
        f"Whole-period performance   |   All games {performance(pairs):.1f}   |   Selected weight {performance(pairs, args.draw_weight):.1f}"
    )


if __name__ == "__main__":
    main()
