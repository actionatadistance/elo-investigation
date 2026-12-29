"""Measure how ignoring draws changes ratings, gaps and errors on identical games."""

import csv
import sys
from collections import defaultdict
from statistics import median

from sample_replay import cohort_names, fit, load, losses, paired


def shifts(source, players, matches):
    # Neither replay needs a final published rating. Retain the full schedule,
    # including players missing from the closing list.
    paths, schedules = fit(matches, players)
    groups = defaultdict(list)
    membership = {}
    for p, path in paths.items():
        membership[p] = set(cohort_names(source, path, players[p]))
        for group in membership[p]:
            groups[group].append(p)
    meetings = defaultdict(list)
    for m in matches:
        for group in membership[m.white] & membership[m.black]:
            meetings[group].append(m)
    for group, members in sorted(groups.items()):
        changes = [paths[p].final.ignoring - paths[p].final.counting for p in members]
        draws = [s for p in members for s in schedules[p] if s.score == 0.5]
        games = meetings[group]
        if not games:
            continue
        gaps = [0, 0]
        errors = [0, 0]
        for m in games:
            w, b = paths[m.white].final[1:], paths[m.black].final[1:]
            squares = losses(m.game.score, paired(m, w, b)[1:])
            for i in (0, 1):
                gaps[i] += abs(w[i] - b[i])
                errors[i] += squares[i]
        yield [
            source,
            group,
            len(members),
            sum(d > 0 for d in changes),
            median(changes),
            len(draws),
            sum(s.rating > s.opponent_rating for s in draws),
            sum(s.rating < s.opponent_rating for s in draws),
            len(games),
            *(f"{g / len(games):.3f}" for g in gaps),
            *(f"{v / (10000 * len(games)):.9f}" for v in errors),
        ]


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "source",
            "cohort",
            "players",
            "higher_ignoring",
            "median_elo_change",
            "player_draws",
            "favorite_draws",
            "underdog_draws",
            "both_in_group",
            "counting_mean_gap",
            "ignoring_mean_gap",
            "counting_mse",
            "ignoring_mse",
        ]
    )
    for source in ("broadcasts", "online"):
        writer.writerows(shifts(source, *load(source)))


if __name__ == "__main__":
    main()
