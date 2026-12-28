"""Check whether the published or simulated rating better predicts later results."""

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from statistics import mean

from counterfactual import as_of, expected_percent
from forecast import fit
from top20 import (
    FIDE_START,
    FIRST,
    LAST,
    Result,
    paths,
    period_games,
    players,
    rating_lists,
    results,
)

SPLIT = FIDE_START
WEIGHTS = {"published": 1, "half": 0.5, "ignore": 0}


@dataclass(frozen=True)
class Observation:
    player: int
    game: Result
    gaps: dict[str, int]


def observations(sample, lists, start, end):
    """Compute predictors before each event, replaying *all* results in this window."""
    selected = period_games(sample, start, end)
    histories = {
        name: paths(selected, lists, start, weight) for name, weight in WEIGHTS.items()
    }
    for pid, games in selected.items():
        for g in games:
            # A late report can belong to a tournament before the training cutoff.
            if g.start < start:
                continue
            gaps = {
                name: as_of(history[pid], g.start) - g.opponent_rating
                for name, history in histories.items()
            }
            if gaps["published"] != g.opening_rating - g.opponent_rating:
                raise ValueError(f"Wrong opening rating for {pid} at {g.event}")
            # All rules see the same games. No cap decisions enter the forecasts.
            if max(map(abs, gaps.values())) <= 400:
                if expected_percent(gaps["published"]) != g.expected:
                    raise ValueError(
                        f"Wrong published expectation for {pid} at {g.event}"
                    )
                yield Observation(pid, g, gaps)


def calibrate(training):
    """Learn the gap-to-score relationship separately for each color and rule."""
    return {
        (name, color): fit(
            (r.gaps[name] / 100, r.game.score)
            for r in training
            if r.game.color == color
        )
        for color in ("white", "black")
        for name in WEIGHTS
    }


def errors(observation, curves):
    score = observation.game.score
    row = {}
    for name, gap in observation.gaps.items():
        row[f"table_{name}"] = (expected_percent(gap) / 100 - score) ** 2
        predicted = curves[name, observation.game.color](gap / 100)
        row[f"fitted_{name}"] = (predicted - score) ** 2
    return row


def summarize(training, test, roster, outside=False, decisive=False):
    """Report paired errors for each player and a pooled result per observation."""

    def include(row):
        return (not outside or not row.game.peer) and (
            not decisive or row.game.score != 0.5
        )

    fitted = [r for r in training if include(r)]
    curves = calibrate(fitted)
    by_player = defaultdict(list)
    for r in test:
        if include(r):
            losses = errors(r, curves)
            by_player[r.player].append(losses)
            by_player[None].append(losses)
    for person in [None, *roster]:
        pid = person.fide_id if person else None
        values = by_player[pid]
        yield {
            "opponents": "outside" if outside else "all",
            "target": "decisive" if decisive else "points",
            "fide_id": pid or "",
            "player": person.display if person else "Pooled",
            "training": len(fitted),
            "test": len(values),
            **{key: mean(v[key] for v in values) for key in values[0]},
        }


def comparison():
    sample, lists, roster = results(), rating_lists(), players()
    training = list(observations(sample, lists, FIRST, SPLIT))
    test = list(observations(sample, lists, SPLIT, LAST))
    for outside in (False, True):
        for decisive in (False, True):
            yield list(summarize(training, test, roster, outside, decisive))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv", action="store_true", help="Include every player as CSV"
    )
    args = parser.parse_args()
    if args.csv:
        writer = None
        for group in comparison():
            for row in group:
                if writer is None:
                    writer = csv.DictWriter(
                        sys.stdout, fieldnames=row, lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(
                    {
                        k: f"{v:.6f}" if isinstance(v, float) else v
                        for k, v in row.items()
                    }
                )
        return

    print("Mean squared error on later games. Smaller is better.")
    print("Fitted models use earlier games and separate curves for White and Black.")
    for overall, *people in comparison():
        print(
            f"\n{overall['opponents'].capitalize()} opponents, {overall['target']} "
            f"({overall['training']:,} training, {overall['test']:,} test results)"
        )
        print(
            "Method   Published      Half    Ignore    Players helped by ignoring draws"
        )
        for method in ("table", "fitted"):
            keys = [f"{method}_{k}" for k in WEIGHTS]
            better = sum(p[keys[2]] < p[keys[0]] for p in people)
            scores = " ".join(f"{overall[k]:9.6f}" for k in keys)
            print(f"{method:<8}{scores}    {better}/{len(people)}")


if __name__ == "__main__":
    main()
