"""Compare two rating pools on identical games, updating both sides within each pool."""

import csv
import sys
from collections import defaultdict
from itertools import groupby
from statistics import mean
from typing import NamedTuple

from counterfactual import expected_percent
from forecast import fit
from paired_forecasts import paired_test
from sample_checks import segments
from sample_replay import load, schedules, update

RULES = ("listed", "entry", "constant", "equal")


class Player(NamedTuple):
    first: int  # used only for cohort selection after entry
    entry_k: int
    games: int
    counting: int
    ignoring: int


def replay(matches, rule="listed"):
    """Seed each player once. All games in a period use the same opening state."""
    if rule not in RULES:
        raise ValueError(f"Unknown simulation rule {rule}")
    pool = {}
    for _, batch in groupby(
        sorted(matches, key=lambda m: m.period), key=lambda m: m.period
    ):
        month = schedules(batch)
        for p, results in month.items():
            if p not in pool:
                first = results[0]
                seed = 2300 if rule == "equal" else first.rating
                pool[p] = Player(first.rating, first.k, 0, seed, seed)

        closing = {}
        for p, results in month.items():
            own = pool[p]
            if rule == "listed":
                k = results[0].k
            elif rule == "entry":
                k = own.entry_k
            else:
                k = 20
            k = min(k, 700 // len(results))
            counting, ignoring = defaultdict(list), defaultdict(list)
            for side in results:
                m = side.match
                other = pool[m.black if p == m.white else m.white]
                event = m.game.broadcast
                counting[event].append(side._replace(opponent_rating=other.counting))
                ignoring[event].append(side._replace(opponent_rating=other.ignoring))
            closing[p] = own._replace(
                games=own.games + len(results),
                counting=update(
                    own.counting, list(counting.values()), k, ignore_draws=False
                ),
                ignoring=update(
                    own.ignoring, list(ignoring.values()), k, ignore_draws=True
                ),
            )
        pool.update(closing)
    return pool


class Observation(NamedTuple):
    event_id: int
    pair: tuple[int, int]
    score: float
    gaps: tuple[int, int]
    elite: bool


def observations(matches, pool):
    """Use the frozen gap on each scale once, from White's perspective."""
    for m in matches:
        if m.white not in pool or m.black not in pool:
            continue
        w, b = pool[m.white], pool[m.black]
        yield Observation(
            m.game.broadcast,
            (m.white, m.black),
            m.game.score,
            (w.counting - b.counting, w.ignoring - b.ignoring),
            min(w.games, b.games) >= 20 and min(w.first, b.first) >= 2600,
        )


def next_year(matches, year):
    """No selection by published gap or availability of a later FIDE rating."""
    cutoff = f"{year}-01"
    earlier = [m for m in matches if m.game.month < cutoff]
    seen = {m.game.broadcast for m in earlier}
    later = [
        m
        for m in matches
        if m.game.month[:4] == str(year)
        and m.period >= cutoff
        and m.game.broadcast not in seen
    ]
    return earlier, later


def calibrate(data):
    """Different slope and White advantage for each rating scale and target."""
    rows = list(data)

    def models(subset):
        return tuple(fit((r.gaps[i] / 100, r.score) for r in subset) for i in (0, 1))

    return models(rows), models([r for r in rows if r.score != 0.5])


class Loss(NamedTuple):
    event_id: int
    pair: tuple[int, int]
    counting: float
    ignoring: float


def outcomes(row, curves=None):
    """Use raw table scores for comparability, then allow separate calibrations."""

    def loss(errors):
        return Loss(row.event_id, row.pair, *errors)

    def calibrated(models):
        return loss(
            (model(gap / 100) - row.score) ** 2
            for model, gap in zip(models, row.gaps, strict=True)
        )

    estimates = [expected_percent(gap) for gap in row.gaps]
    points = loss((p / 100 - row.score) ** 2 for p in estimates)
    yield "points_mse", points
    if curves:
        yield "calibrated_points_mse", calibrated(curves[0])
    if row.score == 0.5:
        yield "drawn_points_mse", points
    else:
        yield "decisive_points_mse", points
        yield (
            "decisive_winner_error",
            loss(
                0.5 if p == 50 else float((p > 50) != (row.score == 1))
                for p in estimates
            ),
        )
        if curves:
            yield "decisive_win_brier", calibrated(curves[1])


def report(rule, cohort, records, curves=None):
    errors = defaultdict(list)
    for obs in records:
        for metric, error in outcomes(obs, curves):
            errors[metric].append(error)
    for metric, games in errors.items():
        counting = mean(g.counting for g in games)
        ignoring = mean(g.ignoring for g in games)
        inference = [""] * 4
        if curves:
            t = paired_test(games, "ignoring", "counting")
            jack = paired_test(games, "ignoring", "counting", group="player")
            inference = [f"{v:.9g}" for v in (t.lower, t.upper, t.p, jack.p)]
        yield [
            rule,
            cohort,
            metric,
            len(games),
            len({g.event_id for g in games}),
            f"{counting:.9f}",
            f"{ignoring:.9f}",
            f"{ignoring - counting:.9g}",
            *inference,
        ]


def calculate(players, matches):
    # Match the previous test exactly for the main comparison. The wide
    # version also keeps >400 point gaps and players missing a January list.
    training, test = segments(matches)
    test = [m for m in test if players[m.white].january and players[m.black].january]
    _, wide = next_year(matches, 2026)
    early, validation = next_year(training, 2025)
    for rule in RULES:
        curves = calibrate(observations(validation, replay(early, rule)))
        pool = replay(training, rule)
        main = list(observations(test, pool))
        yield from report(rule, "training", observations(training, pool))
        yield from report(rule, "later", main, curves)
        yield from report(rule, "later_2600", (r for r in main if r.elite), curves)
        yield from report(rule, "later_wide", observations(wide, pool), curves)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "rule",
            "cohort",
            "metric",
            "games",
            "broadcasts",
            "counting",
            "ignoring",
            "ignoring_minus_counting",
            "lower95",
            "upper95",
            "broadcast_p",
            "player_p",
        ]
    )
    writer.writerows(calculate(*load("broadcasts")))


if __name__ == "__main__":
    main()
