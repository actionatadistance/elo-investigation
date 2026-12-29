"""Compare the two pre-event rating gaps on the same FIDE games, once per game."""

import argparse
import csv
import math
import random
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from functools import cache
from statistics import mean

from counterfactual import as_of, expected_percent
from top20 import FIDE_START, LAST, paths, period_games, rating_lists, results


@dataclass(frozen=True)
class Meeting:
    event_id: str
    event_start: str
    period: str
    white_id: int
    black_id: int
    score_white: float
    published_white: int
    published_black: int
    simulated_white: int
    simulated_black: int
    published_loss: float
    simulated_loss: float
    mixed_loss: float

    @property
    def pair(self):
        return tuple(sorted((self.white_id, self.black_id)))

    @property
    def published_gap(self):
        return abs(self.published_white - self.published_black)

    @property
    def simulated_gap(self):
        return abs(self.simulated_white - self.simulated_black)


def meetings():
    """Take the two independently replayed ratings at the opening of each event."""
    games = period_games(results(), FIDE_START, LAST)
    simulated = paths(games, rating_lists(), FIDE_START, 0)
    for white, records in games.items():
        for g in records:
            if not g.peer or g.color != "white" or g.start < FIDE_START:
                continue
            black = g.peer
            pw, pb = g.opening_rating, g.opponent_rating
            sw = as_of(simulated[white], g.start)
            sb = as_of(simulated[black], g.start)
            gaps = (pw - pb, sw - sb, sw - pb, pw - sb)
            if g.twic_game or max(map(abs, gaps)) > 400:
                raise ValueError(f"Review source or cap in {g.event}")
            if expected_percent(gaps[0]) != g.expected:
                raise ValueError(f"Unexpected published score in {g.event}")
            # The FIDE table and the scores are exact in hundredths.
            y = int(100 * g.score)
            pub, sim, w, b = [(y - expected_percent(gap)) ** 2 for gap in gaps]
            # The mixed comparison gives different predictions from each side.
            # Average their losses. Black's score is 1 - White's.
            yield Meeting(
                g.event,
                g.start,
                g.period,
                white,
                black,
                g.score,
                pw,
                pb,
                sw,
                sb,
                pub / 10000,
                sim / 10000,
                (w + b) / 20000,
            )


def two_sided_t(t, df):
    """Student t two-sided tail for positive integer df, using only the stdlib."""
    if df < 1:
        raise ValueError("Positive degrees of freedom required")
    # With x = sqrt(df) * cot(theta), the tail is proportional to the
    # integral of sin(theta) ** (df - 1) from zero to atan2(sqrt(df), |t|).
    # Integrate the small tail directly to avoid subtraction from one.
    # With thousands of clusters the integrand can peak sharply at the
    # upper limit. Use theta = upper * (1 - u**2) for finer steps there.
    n = 4096
    upper = math.atan2(math.sqrt(df), abs(t))
    area = (
        math.fsum(
            (1 if i in (0, n) else 4 if i % 2 else 2)
            * i
            * math.sin(upper * (1 - (i / n) ** 2)) ** (df - 1)
            for i in range(n + 1)
        )
        * 2
        * upper
        / (3 * n**2)
    )
    total = (
        math.sqrt(math.pi)
        * math.exp(math.lgamma(df / 2) - math.lgamma((df + 1) / 2))
        / 2
    )
    return min(1.0, area / total)


@cache
def critical_95(df):
    low, high = 0.0, 13.0  # The 97.5th percentile for df=1 is 12.706...
    for _ in range(40):
        mid = (low + high) / 2
        if two_sided_t(mid, df) > 0.05:
            low = mid
        else:
            high = mid
    return (low + high) / 2


@dataclass(frozen=True)
class Estimate:
    n: int
    df: int
    difference: float
    se: float
    lower: float
    upper: float
    p: float


def leave_out_players(games, values):
    """Drop every game of each player in turn, keeping pre-event forecasts fixed."""
    # A separate pass per player becomes expensive on the broadcast sample.
    omitted = defaultdict(list)
    for g, value in zip(games, values, strict=True):
        for p in g.pair:
            omitted[p].append(value)
    total = math.fsum(values)
    return [
        (total - math.fsum(v)) / (len(values) - len(v))
        for _, v in sorted(omitted.items())
    ]


def cluster_se(games, values, group):
    if group not in ("event", "pair"):
        raise ValueError("Use event or pair for clustering")
    delta = mean(values)
    totals = Counter()
    for g, value in zip(games, values, strict=True):
        key = g.event_id if group == "event" else g.pair
        totals[key] += value - delta
    k = len(totals)
    if k < 2:
        raise ValueError("Need more than one cluster")
    # Intercept-only cluster sandwich, with G/(G-1) finite-sample correction.
    se = math.sqrt(k / (k - 1) * math.fsum(v * v for v in totals.values())) / len(games)
    return k, se


def paired_test(games, left="simulated_loss", right="published_loss", group="event"):
    """Test equal mean losses. Positive differences favor the right-hand model."""
    values = [getattr(g, left) - getattr(g, right) for g in games]
    delta = mean(values)
    if group == "player":
        # A roster sensitivity check using the ordinary delete-one jackknife.
        reduced = leave_out_players(games, values)
        center, k = mean(reduced), len(reduced)
        se = math.sqrt((k - 1) / k * math.fsum((v - center) ** 2 for v in reduced))
    else:
        k, se = cluster_se(games, values, group)
    if se == 0:
        raise ValueError("Cannot test differences with zero standard error")
    half = se * critical_95(k - 1)
    return Estimate(
        len(games),
        k - 1,
        delta,
        se,
        delta - half,
        delta + half,
        two_sided_t(delta / se, k - 1),
    )


def player_totals(games):
    """One contribution per player in a game. Units are 1/10,000 of squared error."""
    by_event = defaultdict(Counter)
    for g in games:
        difference = round(10000 * (g.simulated_loss - g.published_loss))
        for pid in g.pair:
            by_event[g.event_id][pid] += difference
    totals = Counter()
    for scores in by_event.values():
        totals.update(scores)
    return totals, by_event


def sign_flips(games, replicates, seed=1729):
    """Swap model labels for entire events, keeping each game attached to both players."""
    if replicates < 1:
        raise ValueError("Use a positive number of randomizations")
    totals, by_event = player_totals(games)
    ids = {p: i for i, p in enumerate(sorted(totals))}
    changes = [
        [(ids[p], d) for p, d in scores.items() if d]
        for _, scores in sorted(by_event.items())
    ]

    def most_wins(scores):
        return max(sum(v > 0 for v in scores), sum(v < 0 for v in scores))

    observed = most_wins(totals.values())
    observed_error = abs(sum(totals.values()))
    coin = random.Random(seed).getrandbits
    count_hits = error_hits = 0
    for _ in range(replicates):
        sums = [0] * len(ids)
        for event in changes:
            if coin(1):
                for i, d in event:
                    sums[i] += d
            else:
                for i, d in event:
                    sums[i] -= d
        count_hits += most_wins(sums) >= observed
        error_hits += abs(sum(sums)) >= observed_error
    return (1 + count_hits) / (1 + replicates), (1 + error_hits) / (1 + replicates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", action="store_true", help="Write game-level CSV")
    parser.add_argument(
        "--flips", type=int, default=0, help="Number of event sign flips to simulate"
    )
    args = parser.parse_args()
    if args.flips < 0 or (args.games and args.flips):
        parser.error("Choose --games or a positive --flips count")
    games = list(meetings())
    if args.games:
        writer = csv.DictWriter(
            sys.stdout, fieldnames=asdict(games[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(asdict(g) for g in games)
        return
    scores, _ = player_totals(games)
    print(
        f"Lower error with published ratings for {sum(v > 0 for v in scores.values())}/{len(scores)} players"
    )
    pub, sim, mixed = [
        mean(getattr(g, key) for g in games)
        for key in ("published_loss", "simulated_loss", "mixed_loss")
    ]
    print(f"Published MSE {pub:.9f}    Simulated {sim:.9f}    Mixed {mixed:.9f}")
    print(f"Published error is {1 - pub / sim:.2%} lower than simulated.")
    print(
        f"Switching from mixed to simulated closes {(mixed - sim) / (mixed - pub):.2%} of the gap to published."
    )
    values = [g.simulated_loss - g.published_loss for g in games]
    drawn = math.fsum(
        v for v, g in zip(values, games, strict=True) if g.score_white == 0.5
    )
    print(
        f"Draws account for {drawn / math.fsum(values):.2%} of the observed difference."
    )
    subset_means = leave_out_players(games, values)
    print(
        f"Leaving one player out, the gap ranges from {min(subset_means):.8f} to {max(subset_means):.8f}."
    )
    print("Paired differences in mean squared error. Positive favors the second model.")
    print(
        "Comparison                  Games Groups     Difference             95% interval   Two-sided p"
    )
    for label, subset, left, right, group in [
        ("Sim - pub, by event", games, "simulated_loss", "published_loss", "event"),
        ("Sim - pub, by pair", games, "simulated_loss", "published_loss", "pair"),
        ("Sim - pub, jackknife", games, "simulated_loss", "published_loss", "player"),
        ("Mixed - pub, by event", games, "mixed_loss", "published_loss", "event"),
        ("Mixed - sim, by event", games, "mixed_loss", "simulated_loss", "event"),
        (
            "Sim - pub, decisive only",
            [g for g in games if g.score_white != 0.5],
            "simulated_loss",
            "published_loss",
            "event",
        ),
        (
            "Sim - pub, draws only",
            [g for g in games if g.score_white == 0.5],
            "simulated_loss",
            "published_loss",
            "event",
        ),
    ]:
        x = paired_test(subset, left, right, group)
        print(
            f"{label:<27}{x.n:>6} {x.df + 1:>6} {x.difference:>14.8f}   [{x.lower:.7f}, {x.upper:.7f}]   {x.p:.7g}"
        )
    if args.flips:
        count_p, mean_p = sign_flips(games, args.flips)
        print(
            f"Event label swaps ({args.flips:,} randomizations, seed 1729), two-sided"
        )
        print(
            f"Player count p = {count_p:.7g}    Mean squared error difference p = {mean_p:.7g}"
        )


if __name__ == "__main__":
    main()
