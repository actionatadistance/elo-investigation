"""Compare actual points, expected points and wins in decisive classical games."""

import argparse
from dataclasses import dataclass
from decimal import Decimal

from counterfactual import game_records


@dataclass(frozen=True)
class Summary:
    wins: int
    draws: int
    losses: int
    expected: Decimal

    @property
    def games(self):
        return self.wins + self.draws + self.losses

    @property
    def points(self):
        return self.wins + Decimal(self.draws) / 2

    @property
    def decisive_win_rate(self):
        decisive = self.wins + self.losses
        return self.wins / decisive if decisive else None

    @property
    def score_ceiling(self):
        """Point share if every decisive game were a win, keeping the draws fixed."""
        return 1 - self.draws / (2 * self.games)


def summarize(games):
    games = list(games)
    scores = [Decimal(game["score"]) for game in games]
    if not scores or not set(scores) <= {0, 0.5, 1}:
        raise ValueError("Supply at least one game with scores of 0, 0.5 or 1.")
    expected = [Decimal(game["expected"]) for game in games]
    if not all(0 <= value <= 1 for value in expected):
        raise ValueError("Expected scores must be between 0 and 1.")
    return Summary(scores.count(1), scores.count(0.5), scores.count(0), sum(expected))


def load_games(start=2016, end=2025, min_rating=0, gap=None):
    return [
        g
        for g in game_records()
        if start <= int(g["event_start"][:4]) <= end
        and g["opponent_rating"] >= min_rating
        and (gap is None or gap[0] <= int(g["rating"]) - g["opponent_rating"] <= gap[1])
    ]


def print_row(label, games):
    if not games:
        return
    s = summarize(games)
    record = f"{s.wins}-{s.draws}-{s.losses}"
    wins = s.decisive_win_rate
    win_pct = "n/a" if wins is None else f"{wins:.1%}"
    print(
        f"{label:<11} {s.games:>4} {record:>12} {s.draws / s.games:>7.1%}"
        f" {win_pct:>10} {s.points / s.games:>8.2%} {s.expected / s.games:>8.2%}"
        f" {s.points - s.expected:>+9.2f}"
    )
    return s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--min-rating",
        type=int,
        default=2700,
        help="Minimum opponent rating (default 2700)",
    )
    parser.add_argument("--opponent", help="Match part of the opponent's name")
    parser.add_argument("--event", help="Filter by FIDE event ID")
    dates = parser.add_mutually_exclusive_group()
    dates.add_argument("--year", type=int, help="Filter by event start year")
    dates.add_argument(
        "--years",
        type=int,
        nargs=2,
        metavar=("FIRST", "LAST"),
        help="Inclusive event years (default 2016 2025)",
    )
    parser.add_argument(
        "--gap",
        type=int,
        nargs=2,
        metavar=("MIN", "MAX"),
        help="Carlsen's rating minus his opponent's",
    )
    args = parser.parse_args()
    first, last = (
        (args.year, args.year) if args.year is not None else args.years or (2016, 2025)
    )
    if not 2016 <= first <= last <= 2026:
        parser.error("choose event years between 2016 and 2026")
    if args.gap and args.gap[0] > args.gap[1]:
        parser.error("the minimum gap must be no larger than the maximum")

    games = [
        g
        for g in load_games(first, last, args.min_rating, args.gap)
        if (args.event is None or g["event_id"] == args.event)
        and (not args.opponent or args.opponent.casefold() in g["opponent"].casefold())
    ]
    if not games:
        parser.error(
            "No matching games. Try a lower --min-rating or a different filter."
        )

    filters = ["Carlsen", str(first) if first == last else f"{first}–{last}"]
    if args.gap:
        filters.append(f"rating gap {args.gap[0]} to {args.gap[1]}")
    if args.min_rating:
        filters.append(f"opponents rated {args.min_rating}+")
    if args.opponent:
        filters.append(f"vs {args.opponent}")
    if args.event:
        filters.append(f"event {args.event}")
    print("  |  ".join(filters))
    print(
        "               N        W-D-L   Draws   Won dec.    Score     FIDE     Δ pts"
    )
    summary = print_row("Combined", games)
    for color in ("white", "black"):
        print_row(f"As {color.title()}", [g for g in games if g["color"] == color])
    print(
        f"\nPoints scored {summary.points:.1f} of {summary.games}"
        f"   |   FIDE expected {summary.expected:.2f}"
    )
    if summary.decisive_win_rate is None:
        print("All games were drawn. The decisive win rate is undefined.")
    else:
        print(
            f"With the same draws, the highest possible score was {summary.score_ceiling:.2%}."
        )


if __name__ == "__main__":
    main()
