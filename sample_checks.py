"""Score draw probabilities and check frozen endpoints on subsequent games."""

import csv
import sys
from collections import defaultdict
from statistics import mean
from typing import NamedTuple

from compare import BANDS
from draws import brier
from forecast import draw_curve, split
from paired_forecasts import paired_test
from sample_replay import Ratings, fit, load, one_player, paired, schedules


def segments(matches):
    """Fit on every earlier game. Use the same later games as the draw study."""
    training = [m for m in matches if m.game.month < "2026"]
    _, later = split([m.game for m in matches])
    held_out = set(later)
    # Filter the original rows to retain multiplicity even for identical results.
    test = [m for m in matches if m.game in held_out and m.period >= "2026-01"]
    return training, test


def features(own, other):
    """Pair each gap with its own lower-rating band. Extend the first band downward."""
    bands = BANDS["broadcasts"]
    return [
        (max((v for v in bands if v <= min(a, b)), default=bands[0]), abs(a - b) / 100)
        for a, b in zip(own, other, strict=True)
    ]


def curves(training, paths, both):
    """Use opening gaps before 2026 to fit a separate curve for each method."""
    observations = [defaultdict(list) for _ in Ratings._fields]
    for m in training:
        w, b = (paths[p].opening[m.period] for p in (m.white, m.black))
        ratings = [(w, b)] if both else [(w, [b.published] * 3), (b, [w.published] * 3)]
        for own, other in ratings:
            for v, (band, x) in zip(observations, features(own, other), strict=True):
                v[None].append((x, m.game.score))
                v[band].append((x, m.game.score))
    return [
        {b: draw_curve(games) for b, games in groups.items()} for groups in observations
    ]


class Loss(NamedTuple):
    event_id: int
    pair: tuple[int, int]
    published: float
    counting: float
    ignoring: float


def comparisons(matches, paths, both):
    """Eligibility and endpoints depend only on the fitted session."""
    valid = {p for p, r in paths.items() if r.final.published is not None}
    if both:
        for m in matches:
            if m.white not in valid or m.black not in valid:
                continue
            w, b = paths[m.white], paths[m.black]
            yield (
                (w, b),
                m,
                features(w.final, b.final),
                paired(m, w.final, b.final)[1:],
                m.game.score,
            )
    else:
        for p, schedule in schedules(matches).items():
            if p not in valid:
                continue
            r = paths[p]
            for side, estimates in one_player(schedule, r.final):
                xs = features(r.final, [side.opponent_rating] * 3)
                yield (r,), side.match, xs, estimates[1:], side.score


def summarize(losses, later):
    average = [
        f"{mean(getattr(row, k) for row in losses):.9f}" for k in Ratings._fields
    ]
    result = [len(losses), len({r.event_id for r in losses}), *average]
    if later:
        for right in ("published", "counting"):
            t = paired_test(losses, "ignoring", right)
            jack = paired_test(losses, "ignoring", right, group="player")
            result.extend(
                [f"{v:.9g}" for v in (t.difference, t.lower, t.upper, t.p, jack.p)]
            )
    else:
        result.extend([""] * 10)
    return result


def result_losses(key, estimates, score):
    """Split identical forecasts after scoring. Equal expected points split the pick."""
    points = Loss(*key, *((p / 100 - score) ** 2 for p in estimates))
    yield "points_mse", points
    if score == 0.5:
        yield "drawn_points_mse", points
    else:
        yield "decisive_points_mse", points
        errors = [
            0.5 if p == 50 else float((p > 50) != (score == 1)) for p in estimates
        ]
        yield "decisive_winner_error", Loss(*key, *errors)


def check(matches, paths, both, models, *, later):
    values = defaultdict(list)
    for players, m, xs, estimates, score in comparisons(matches, paths, both):
        groups = ["all"]
        if all(r.games >= 20 for r in players):
            groups.append("20+ games")
            if all(r.first >= 2600 for r in players):
                groups.append("20+ games 2600+")
        key = (m.game.broadcast, (m.white, m.black))
        for use_level, metric in [(False, "draw_brier"), (True, "level_draw_brier")]:
            errors = [
                brier(model[band if use_level else None](x), score)
                for model, (band, x) in zip(models, xs, strict=True)
            ]
            draw = Loss(*key, *errors)
            for name in groups:
                values[name, metric].append(draw)
        if later:
            for metric, loss in result_losses(key, estimates, score):
                for name in groups:
                    values[name, metric].append(loss)
    for (group, target), data in sorted(values.items()):
        yield [
            "2026" if later else "session",
            "both" if both else "one",
            group,
            target,
            *summarize(data, later),
        ]


def calculate(players, matches):
    training, test = segments(matches)
    early, _ = fit(training, players, january=True)
    full, _ = fit(matches, players)
    for both in (False, True):
        models = curves(training, early, both)
        yield from check(matches, full, both, models, later=False)
        yield from check(test, early, both, models, later=True)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "sample",
            "frozen",
            "cohort",
            "metric",
            "results",
            "broadcasts",
            *Ratings._fields,
            *(
                f"ignoring_minus_{model}_{stat}"
                for model in ("published", "counting")
                for stat in ("difference", "lower95", "upper95", "p", "player_p")
            ),
        ]
    )
    writer.writerows(calculate(*load("broadcasts")))


if __name__ == "__main__":
    main()
