"""Follow the December 2026 FIDE Open top 20 under alternative draw weights."""

import argparse
import csv
import gzip
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from itertools import groupby

from counterfactual import DATA, Game, as_of, event_change, event_rating, replay, rows

FIRST = "2016-01-01"
REPLAY_START = FIRST
FIDE_START = "2021-07-01"
LAST = "2026-12-01"


@dataclass(frozen=True)
class Player:
    rank: int
    fide_id: int
    name: str
    published: int

    @property
    def display(self):
        exceptions = {
            8603405: "Wei Yi",
            25059530: "R Praggnanandhaa",
            35009192: "Arjun Erigaisi",
            12401137: "Le Quang Liem",
        }
        return exceptions.get(self.fide_id, " ".join(self.name.split(", ")[::-1]))


@dataclass(frozen=True)
class Result(Game):
    color: str = ""
    peer: int | None = None
    expected: int = 0  # Published expected score in hundredths
    twic_game: int | None = None


def players():
    return [
        Player(int(p["rank"]), int(p["fide_id"]), p["name"], int(p["published"]))
        for p in rows("top20.csv")
    ]


def rating_lists():
    lists = defaultdict(dict)
    for row in rows("top20_lists.csv"):
        lists[int(row["fide_id"])][row["period"]] = int(row["published"])
    return dict(lists)


def parse_game(g):
    return Result(
        period=g["period"],
        event=str(g["event_id"]),
        start=g["event_start"],
        opponent_rating=int(g["opponent_rating"]),
        score=float(g["score"]),
        k=int(g["k"]),
        opening_rating=int(g["rating"]),
        color=g["color"],
        peer=int(g["peer_id"]) if g["peer_id"] else None,
        expected=int(g["expected_pct"]),
        twic_game=int(g.get("twic_game") or 0) or None,
    )


def results():
    sample = {p.fide_id: [] for p in players()}
    with gzip.open(
        DATA / "top20_games.csv.gz", "rt", newline="", encoding="utf-8"
    ) as f:
        for row in csv.DictReader(f):
            sample[int(row["fide_id"])].append(parse_game(row))
    return sample


def period_games(sample, start, end):
    """Select games by the month in which they were rated, keeping idle players."""
    filtered = {
        pid: [g for g in games if start < g.period <= end]
        for pid, games in sample.items()
    }
    counts = {pid: Counter(g.period for g in games) for pid, games in filtered.items()}
    for row in rows("top20_lists.csv"):
        pid, month = int(row["fide_id"]), row["period"]
        if (
            pid in counts
            and start < month <= end
            and counts[pid][month] != int(row["games"])
        ):
            raise ValueError(f"Missing or extra games for {pid} in {month}")
    return filtered


def paths(sample, lists, start, weight):
    """Replay each player independently, holding all opponent ratings fixed."""
    return {
        pid: replay(games, weight, start, initial_rating=lists[pid][start])
        for pid, games in sample.items()
    }


def events_for(games):
    """Keep game order within each report so ties for the single cap are stable."""
    events = defaultdict(list)
    for g in games:
        events[g.period, g.event].append(g)
    return events.values()


def record(games):
    scores = Counter(g.score for g in games)
    return scores[1], scores[0.5], scores[0]


def monthly(roster, sample, lists, start, end, weight=0):
    """Yield complete timelines. The starting list precedes the first update."""
    games = period_games(sample, start, end)
    simulated = paths(games, lists, start, weight)
    for p in roster:
        pid = p.fide_id
        by_month = defaultdict(list)
        for g in games[pid]:
            by_month[g.period].append(g)
        current = lists[pid][start]
        for date, actual in sorted(lists[pid].items()):
            if not start <= date <= end:
                continue
            current = simulated[pid].get(date, current)
            w, d, l = record(by_month[date])
            source = ""
            if by_month[date]:
                source = "TWIC" if by_month[date][0].twic_game else "FIDE"
            yield {
                "fide_id": pid,
                "player": p.display,
                "period": date,
                "published": actual,
                "simulated": current,
                "gap": current - actual,
                "wins": w,
                "draws": d,
                "losses": l,
                "game_source": source,
                "points": f"{w + d / 2:.1f}",
                "expected_points": f"{sum(g.expected for g in by_month[date]) / 100:.2f}",
            }


def effects(roster, sample, lists, start, end, weight=0):
    """Split the final gap into draw weighting, updated expectations and rounding."""
    games = period_games(sample, start, end)
    simulated = paths(games, lists, start, weight)
    weight = Decimal(str(weight))
    for p in roster:
        pid = p.fide_id
        history = simulated[pid]
        original = drawn = revised = Decimal(0)
        ordered = sorted(games[pid], key=lambda g: (g.period, g.event))
        for _, group in groupby(ordered, key=lambda g: (g.period, g.event)):
            event = list(group)
            opening = event_rating(history, event[0], start)
            revised += event_change(event, opening, weight)
            for g in event:
                delta = Decimal(int(100 * g.score) - g.expected) * g.k / 100
                original += delta
                if g.score == 0.5:
                    drawn += delta
        direct = (weight - 1) * drawn or Decimal(0)
        gap = as_of(history, end) - lists[pid][end]
        yield {
            "fide_id": pid,
            "player": p.display,
            "draw_effect": direct,
            "recalculation": revised - original - direct,
            "rounding": gap - (revised - original),
            "gap": gap,
        }


def ratings_table(roster, sample, lists, start, end, weight):
    games = period_games(sample, start, end)
    simulated = paths(games, lists, start, weight)
    print(f"Draw weight {weight:.1%}   |   {start[:7]} through {end[:7]}")
    inferred = {(p, g.period) for p, gs in games.items() for g in gs if g.twic_game}
    if inferred:
        print(
            f"Provisional replay including {len(inferred)} player-months from The Week in Chess."
        )
    print(
        "Player                       Games  Start   FIDE    Sim     Gap   Peak   First peak"
    )
    for p in sorted(roster, key=lambda p: -lists[p.fide_id][end]):
        pid = p.fide_id
        path = simulated[pid]
        peak = max(path, key=path.get)
        rating = path[max(path)]
        actual = lists[pid][end]
        print(
            f"{p.display:<28} {len(games[pid]):>5} {lists[pid][start]:>6} {actual:>6} "
            f"{rating:>6} {rating - actual:>+7} {path[peak]:>6}   {peak[:7]}"
        )


def versus_table(roster, sample, player_id):
    player = next(p for p in roster if p.fide_id == player_id)
    print(f"{player.display} vs the other 19 players on the December 2026 list")
    print("Opponent                     N      W-D-L   Points  Expected")

    def line(name, games):
        wdl = "-".join(str(x) for x in record(games))
        print(
            f"{name:<25} {len(games):>4} {wdl:>10} "
            f"{sum(g.score for g in games):>8.1f} {sum(g.expected for g in games) / 100:>9.2f}"
        )

    own = [g for g in sample[player_id] if g.peer]
    for p in roster:
        if p != player:
            line(p.display, [g for g in own if g.peer == p.fide_id])
    line("All peers", own)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--start", default=REPLAY_START[:7], help="Starting list, YYYY-MM"
    )
    parser.add_argument("--through", default=LAST[:7], help="Last list, YYYY-MM")
    parser.add_argument(
        "--draw-weight",
        type=float,
        default=0,
        help="Draw weight from 0 to 1 (default 0)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--history", action="store_true", help="Monthly CSV, including inactive lists"
    )
    mode.add_argument(
        "--effects", action="store_true", help="CSV breaking down the final rating gap"
    )
    mode.add_argument(
        "--versus",
        action="store_true",
        help="Head-to-head records for --player (default Carlsen)",
    )
    parser.add_argument("--player", help="One player by name or FIDE ID")
    args = parser.parse_args()
    start, end = args.start + "-01", args.through + "-01"
    roster = players()
    lists = rating_lists()
    dates = lists[roster[0].fide_id]
    if start not in dates or end not in dates or not REPLAY_START <= start < end:
        parser.error(
            f"choose a start and a later end between {REPLAY_START[:7]} and {LAST[:7]}"
        )
    if not 0 <= args.draw_weight <= 1:
        parser.error("use a draw weight between zero and one")
    if args.draw_weight and args.versus:
        parser.error("--draw-weight applies only to the replay")
    selected = roster
    if args.player:
        selected = [
            p
            for p in roster
            if args.player == str(p.fide_id)
            or args.player.casefold() in p.display.casefold()
        ]
        if len(selected) != 1:
            parser.error("choose a unique player name or FIDE ID from data/top20.csv")
    sample = results()
    if args.versus:
        versus_table(roster, period_games(sample, start, end), selected[0].fide_id)
    else:
        sample = {p.fide_id: sample[p.fide_id] for p in selected}
        if args.history or args.effects:
            build = monthly if args.history else effects
            records = build(selected, sample, lists, start, end, args.draw_weight)
            first = next(records)
            writer = csv.DictWriter(sys.stdout, fieldnames=first, lineterminator="\n")
            writer.writeheader()
            writer.writerow(first)
            writer.writerows(records)
        else:
            ratings_table(selected, sample, lists, start, end, args.draw_weight)


if __name__ == "__main__":
    main()
