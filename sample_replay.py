"""Freeze and score final ratings in the two linked Lichess samples."""

import argparse
import csv
import gzip
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import groupby
from typing import NamedTuple

from compare import BANDS, Game, band_name, sample
from counterfactual import DATA, event_expectations, expected_percent, rounded_change


class Player(NamedTuple):
    final: int | None
    january: int | None
    listed: int | None
    rank: int | None = None


class Match(NamedTuple):
    game: Game
    period: str  # matched rating month, or chronological game number online
    white: int  # local keys, separate for each sample
    black: int
    white_k: int
    black_k: int


def records(source, suffix):
    path = DATA / f"{source}_{suffix}.csv.gz"
    with gzip.open(path, "rt", newline="", encoding="ascii") as f:
        reader = csv.reader(f)
        next(reader)
        yield from reader


def load(source):
    players = {
        int(p): Player(*(int(v) if v else None for v in data))
        for p, *data in records(source, "players")
    }
    games = []
    for game, (period, *data) in zip(
        sample(source), records(source, "links"), strict=True
    ):
        m = Match(game, period, *map(int, data))
        if m.white == m.black or m.white not in players or m.black not in players:
            raise ValueError("Missing or duplicated player")
        if min(m.white_k, m.black_k) <= 0:
            raise ValueError("Invalid K")
        games.append(m)
    return players, games


class Side(NamedTuple):
    match: Match
    rating: int
    opponent_rating: int
    score: float
    k: int

    @property
    def start(self):
        month = (
            self.match.period if self.match.game.broadcast else self.match.game.month
        )
        return month + "-01"


def schedules(matches):
    by_player = defaultdict(list)
    for m in matches:
        g = m.game
        by_player[m.white].append(Side(m, g.white, g.black, g.score, m.white_k))
        by_player[m.black].append(Side(m, g.black, g.white, 1 - g.score, m.black_k))
    return by_player


def events(schedule):
    """One update per matched list month. Preserve file order within a broadcast."""
    ordered = sorted(schedule, key=lambda s: (s.match.period, s.match.game.broadcast))
    for period, batch in groupby(ordered, lambda s: s.match.period):
        yield (
            period,
            [list(e) for _, e in groupby(batch, lambda s: s.match.game.broadcast)],
        )


def expectations(event, rating):
    if event[0].match.game.broadcast:
        return event_expectations(event, rating)
    return [expected_percent(rating - side.opponent_rating) for side in event]


def update(rating, tournaments, k, *, ignore_draws):
    change = 0
    for event in tournaments:
        if ignore_draws:
            event = [side for side in event if side.score != 0.5]
        if not event:
            continue
        for side, e in zip(event, expectations(event, rating), strict=True):
            change += k * (int(100 * side.score) - e)
    period = tournaments[0][0].start
    return rating + rounded_change(period, Decimal(change) / 100)


class Ratings(NamedTuple):
    published: int | None
    counting: int
    ignoring: int


class Replay(NamedTuple):
    games: int
    first: int
    final: Ratings
    opening: dict[str, Ratings]


def replay(schedule, published):
    opening = {}
    for period, tournaments in events(schedule):
        first = tournaments[0][0]
        if not opening:
            start = counting = ignoring = first.rating
        opening[period] = Ratings(first.rating, counting, ignoring)
        if any(
            (s.rating, s.k) != (first.rating, first.k) for e in tournaments for s in e
        ):
            raise ValueError(f"Inconsistent rating or K for {period}")
        # Use the same K in both replays, including the same number of games
        # for the 700-point limit. Each online game is its own period.
        k = min(first.k, 700 // sum(map(len, tournaments)))
        counting = update(counting, tournaments, k, ignore_draws=False)
        ignoring = update(ignoring, tournaments, k, ignore_draws=True)
    if not opening:
        raise ValueError("Empty schedule")
    return Replay(len(schedule), start, Ratings(published, counting, ignoring), opening)


def fit(matches, players, *, january=False):
    by_player = schedules(matches)
    paths = {
        p: replay(gs, players[p].january if january else players[p].final)
        for p, gs in by_player.items()
    }
    return paths, by_player


def one_player(schedule, final):
    """Keep every opponent at the original rating. Score draws after applying caps."""
    for _, tournaments in events(schedule):
        for event in tournaments:
            forecasts = [
                expectations(event, rating) for rating in (event[0].rating, *final)
            ]
            yield from zip(event, zip(*forecasts, strict=True), strict=True)


def paired(m, white, black):
    """Both endpoints, one complementary expectation per game, as in final_ratings."""
    gaps = [m.game.white - m.game.black]
    gaps.extend(w - b for w, b in zip(white, black, strict=True))
    return tuple(map(expected_percent, gaps))


def losses(score, estimates):
    actual = int(score * 100)
    return tuple((actual - e) ** 2 for e in estimates)


TARGETS = ("all", "draw", "decisive")
MODELS = ("event", "published", "counting", "ignoring")


class Totals:
    """Pool integer losses and count player-level winners separately."""

    def __init__(self):
        self.n = 0
        self.sums = [0] * len(MODELS)
        self.wins = Counter()

    def add(self, squares):
        self.n += 1
        for i, e in enumerate(squares):
            self.sums[i] += e

    def add_player(self, other):
        if not other.n:
            return
        self.n += other.n
        for i, e in enumerate(other.sums):
            self.sums[i] += e
        _, pub, _, sim = other.sums
        self.wins[
            "published" if pub < sim else "ignoring" if pub > sim else "ties"
        ] += 1

    def row(self):
        mse = [f"{v / (10000 * self.n):.9f}" for v in self.sums]
        players = [
            self.wins.total(),
            self.wins["published"],
            self.wins["ignoring"],
            self.wins["ties"],
        ]
        return [self.n, *mse, *(players if self.wins else [""] * 4)]


def cohort_names(source, path, player):
    yield "all"
    if player.rank:
        yield "Top 20"
    if path.games < 20:
        return
    yield "20+ games"
    if source == "online":
        return
    if path.games >= 50:
        yield "50+ games"
    b = max(k for k in BANDS[source] if k <= path.first)
    yield "20+ games " + band_name(source, b)
    if b >= 2600 and not player.rank:
        yield "20+ games 2600+ outside Top 20"
    if player.listed and 0.8 <= path.games / player.listed <= 1:
        yield "20+ games 80-100% coverage"
        if b >= 2600:
            yield "20+ games 2600+ 80-100% coverage"


def evaluate(source, players, matches):
    paths, by_player = fit(matches, players)
    cohorts = {
        p: set(cohort_names(source, path, players[p]))
        for p, path in paths.items()
        if path.final.published is not None
    }
    totals = defaultdict(Totals)
    for p, groups in cohorts.items():
        individual = {name: Totals() for name in TARGETS}
        for side, estimates in one_player(by_player[p], paths[p].final):
            score = side.score
            squares = losses(score, estimates)
            individual["all"].add(squares)
            individual["draw" if score == 0.5 else "decisive"].add(squares)
        for group in groups:
            for name, values in individual.items():
                totals["one", group, name].add_player(values)

    for m in matches:
        if m.white not in cohorts or m.black not in cohorts:
            continue
        estimates = paired(m, paths[m.white].final, paths[m.black].final)
        squares = losses(m.game.score, estimates)
        target = "draw" if m.game.score == 0.5 else "decisive"
        for group in cohorts[m.white] & cohorts[m.black]:
            totals["both", group, "all"].add(squares)
            totals["both", group, target].add(squares)
    for key, values in sorted(totals.items()):
        if values.n:
            yield [source, *key, *values.row()]


def player_rows(players, matches, *, roster_only=False):
    """Export the per-player fit using local keys, or names for the public roster."""
    if roster_only:
        from top20 import players as roster

        ids = {player.rank: p for p, player in players.items() if player.rank}
        labels = {}
        for person in roster():
            p = ids[person.rank]
            if players[p].final != person.published:
                raise ValueError(f"Endpoint mismatch for {person.display}")
            labels[p] = person.display
    else:
        labels = {p: p for p, info in players.items() if info.final is not None}

    games = schedules(m for m in matches if m.white in labels or m.black in labels)
    yield [
        "player",
        "first_rating",
        "games",
        "listed_games",
        "draws",
        "points",
        *Ratings._fields,
        *(f"{m}_points" for m in MODELS),
        *(f"{m}_mse" for m in MODELS),
    ]
    for p, label in labels.items():
        path = replay(games[p], players[p].final)
        totals = Totals()
        expected = [0] * len(MODELS)
        for side, estimates in one_player(games[p], path.final):
            totals.add(losses(side.score, estimates))
            for i, v in enumerate(estimates):
                expected[i] += v
        yield [
            label,
            path.first,
            path.games,
            players[p].listed,
            sum(s.score == 0.5 for s in games[p]),
            sum(s.score for s in games[p]),
            *path.final,
            *(f"{v / 100:.2f}" for v in expected),
            *totals.row()[1:5],
        ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--source", choices=["broadcasts", "online"])
    options.add_argument(
        "--players",
        choices=["broadcasts", "online"],
        help="Individual fits for players with a published endpoint",
    )
    options.add_argument(
        "--roster",
        action="store_true",
        help="Individual broadcast results for the FIDE top 20",
    )
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.roster or args.players:
        writer.writerows(
            player_rows(*load(args.players or "broadcasts"), roster_only=args.roster)
        )
        return
    writer.writerow(
        [
            "source",
            "frozen",
            "cohort",
            "outcome",
            "results",
            *(name + "_mse" for name in MODELS),
            "players",
            "published_better",
            "ignoring_better",
            "ties",
        ]
    )
    for source in [args.source] if args.source else ["broadcasts", "online"]:
        writer.writerows(evaluate(source, *load(source)))


if __name__ == "__main__":
    main()
