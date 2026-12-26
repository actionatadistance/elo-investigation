"""Compare actual points, expected points and wins in decisive classical games."""

import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

SAMPLE = Path(__file__).resolve().parent / "data" / "carlsen.csv"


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


def load_games():
    with SAMPLE.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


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
    parser.add_argument("--year", type=int, help="Filter by event start year")
    args = parser.parse_args()

    games = [
        g
        for g in load_games()
        if int(g["opponent_rating_used"]) >= args.min_rating
        and (args.event is None or g["event_id"] == args.event)
        and (args.year is None or int(g["event_start"][:4]) == args.year)
        and (not args.opponent or args.opponent.casefold() in g["opponent"].casefold())
    ]
    if not games:
        parser.error(
            "No matching games. Try a lower --min-rating or a different filter."
        )

    filters = ["Carlsen", str(args.year or "2016–2025")]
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
