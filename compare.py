"""Compare favorites with similar rating advantages across levels of play."""

import argparse
import csv
import gzip
import random
from collections import Counter, defaultdict
from statistics import mean, quantiles
from typing import NamedTuple

from counterfactual import DATA, expected_percent

BANDS = {
    "broadcasts": (2000, 2200, 2400, 2500, 2600),
    "online": (0, 1400, 1600, 1800, 2000),
}


class Game(NamedTuple):
    month: str
    broadcast: int
    white: int
    black: int
    score: float  # White's points

    @property
    def lower(self):
        return min(self.white, self.black)

    @property
    def gap(self):
        return abs(self.white - self.black)

    @property
    def favorite_score(self):
        if self.white == self.black:
            raise ValueError("No favorite in an equal-rated game")
        return self.score if self.white > self.black else 1 - self.score


def sample(source):
    with gzip.open(DATA / f"{source}.csv.gz", "rt", newline="", encoding="ascii") as f:
        reader = csv.reader(f)
        next(reader)
        for month, broadcast, white, black, score in reader:
            yield Game(month, int(broadcast or 0), int(white), int(black), float(score))


def groups(source, low, high, year=None):
    bands = BANDS[source]
    result = {b: [] for b in bands}
    for game in sample(source):
        if not low <= game.gap <= high or (year and not game.month.startswith(year)):
            continue
        band = max(b for b in bands if b <= game.lower)
        result[band].append(game)
    return result


def band_name(source, band):
    bands = BANDS[source]
    index = bands.index(band)
    if index == len(bands) - 1:
        return f"{band}+"
    if index == 0 and band == 0:
        return f"<{bands[1]}"
    return f"{band}-{bands[index + 1] - 1}"


class Rates(NamedTuple):
    draws: float
    decisive: float | None
    points: float


def rates(wins, draws, losses):
    total = wins + draws + losses
    if not total:
        raise ValueError("Empty sample")
    return Rates(
        draws / total,
        wins / (wins + losses) if wins + losses else None,
        (wins + 0.5 * draws) / total,
    )


def record(games):
    scores = Counter(g.favorite_score for g in games)
    return scores[1], scores[0.5], scores[0]


def strata(games):
    """Each integer advantage and color gets its own cell."""
    cells = defaultdict(list)
    for g in games:
        cells[g.gap, g.white > g.black].append((g.broadcast, g.favorite_score))
    return cells


def standardized(cells, weights=None):
    """Average outcome frequencies across cells before conditioning on a decision."""
    wins, draws, losses = 0, 0, 0
    for games in cells.values():
        w, d, l = 0, 0, 0
        for cluster, score in games:
            weight = 1 if weights is None else weights[cluster]
            if score == 1:
                w += weight
            elif score == 0.5:
                d += weight
            else:
                l += weight
        total = w + d + l
        wins += w / total
        draws += d / total
        losses += l / total
    return rates(wins, draws, losses)


def matched_differences(lower, upper, repeats, seed=1729):
    """Reweight broadcasts together. Positive weights keep every cell populated."""
    if set(lower) != set(upper):
        raise ValueError("Cannot compare groups with different gap and color cells")
    labels = sorted(
        {
            cluster
            for cells in (lower, upper)
            for pairs in cells.values()
            for cluster, _ in pairs
        }
    )
    rng = random.Random(seed)

    def difference(weights=None):
        a, b = standardized(lower, weights), standardized(upper, weights)
        if a.decisive is None or b.decisive is None:
            raise ValueError("Each group needs at least one decisive game")
        return tuple(y - x for x, y in zip(a, b, strict=True))

    draws = []
    for _ in range(repeats):
        weights = {label: rng.expovariate(1) for label in labels}
        draws.append(difference(weights))
    for field, estimate, values in zip(
        Rates._fields, difference(), zip(*draws), strict=True
    ):
        cutoffs = quantiles(values, n=40, method="inclusive")
        yield field, estimate, cutoffs[0], cutoffs[-1]


def format_rates(stats):
    conditional = "n/a" if stats.decisive is None else f"{stats.decisive:.2%}"
    return f"{stats.draws:>8.2%} {conditional:>9} {stats.points:>8.2%}"


def print_record(label, games, fide):
    wdl = record(games)
    result = "-".join(map(str, wdl))
    forecast = (
        f" {mean(expected_percent(g.gap) for g in games) / 100:>8.2%}" if fide else ""
    )
    print(
        f"{label:<11} {len(games):>6} {result:>17} {format_rates(rates(*wdl))} {mean(g.gap for g in games):>6.1f}{forecast}"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", choices=BANDS, default="broadcasts")
    p.add_argument("--min-gap", type=int, default=75)
    p.add_argument("--max-gap", type=int, default=124)
    p.add_argument("--year", choices=["2024", "2025", "2026"])
    p.add_argument(
        "--resamples",
        type=int,
        default=0,
        help="Reweight broadcasts for the highest vs lowest band",
    )
    args = p.parse_args()
    source = args.source
    if not 1 <= args.min_gap <= args.max_gap:
        p.error("choose a positive gap range")
    if args.resamples and (source != "broadcasts" or args.resamples < 40):
        p.error("use at least 40 resamples with broadcasts")
    bands = groups(source, args.min_gap, args.max_gap, args.year)
    total = sum(map(len, bands.values()))
    if not total:
        p.error("no games in range")
    fide = source == "broadcasts"
    label = (
        "Long broadcasts, FIDE ratings" if fide else "Online classical, Lichess ratings"
    )
    print(f"{label}  |  Gap {args.min_gap}-{args.max_gap}  |  {total:,} games")
    print(
        "Lower rated      N             W-D-L    Draws  Won dec.    Score    Gap"
        + ("    Table" if fide else "")
    )
    complete = {}
    for band, games in bands.items():
        if not games:
            continue
        print_record(band_name(source, band), games, fide)
        cells = strata(games)
        if len(cells) == 2 * (args.max_gap - args.min_gap + 1):
            complete[band] = cells
    print_record("Combined", [g for group in bands.values() for g in group], fide)
    if complete:
        print(
            "\nEqual weight per exact gap and color. Only fully covered bands are shown."
        )
        print("Lower rated    Draws  Won dec.    Score")
        for band, cells in complete.items():
            print(f"{band_name(source, band):<11} {format_rates(standardized(cells))}")
    if args.resamples:
        lo, hi = BANDS[source][0], BANDS[source][-1]
        if lo not in complete or hi not in complete:
            p.error("both endpoint bands need games for every gap and color")
        print(
            f"\n{band_name(source, hi)} minus {band_name(source, lo)}, percentage points"
        )
        print(f"Middle 95% across {args.resamples} broadcast reweightings")
        for field, estimate, left, right in matched_differences(
            complete[lo], complete[hi], args.resamples
        ):
            print(
                f"{field:<10} {100 * estimate:>+6.2f}  [{100 * left:+.2f}, {100 * right:+.2f}]"
            )


if __name__ == "__main__":
    main()
