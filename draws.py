"""Test forecasts of a draw versus a decisive game on later tournament results."""

from collections import defaultdict
from statistics import mean
from typing import NamedTuple

from compare import band_name, sample
from forecast import band, draw_curve, split
from paired_forecasts import meetings, paired_test


def brier(probability, points):
    """The outcome is 1 for a draw and 0 for either win."""
    return (probability - (points == 0.5)) ** 2


class BroadcastLoss(NamedTuple):
    event_id: int
    constant: float
    gap: float
    level: float
    combined: float


def broadcast_losses(training, test):
    def curve(games):
        return draw_curve((g.gap / 100, g.score) for g in games)

    def rate(games):
        return mean(g.score == 0.5 for g in games)

    groups = defaultdict(list)
    for g in training:
        groups[band(g)].append(g)
    base = rate(training)
    pooled = curve(training)
    rates = {b: rate(gs) for b, gs in groups.items()}
    curves = {b: curve(gs) for b, gs in groups.items()}
    losses = []
    for g in test:
        x, b = g.gap / 100, band(g)
        losses.append(
            BroadcastLoss(
                g.broadcast,
                brier(base, g.score),
                brier(pooled(x), g.score),
                brier(rates[b], g.score),
                brier(curves[b](x), g.score),
            )
        )
    return losses, curves


class EliteLoss(NamedTuple):
    event_id: str
    constant: float
    published: float
    simulated: float


def elite_split(games):
    """Only train on results available in the January 2026 list."""
    cutoff = "2026-01-01"
    return (
        [g for g in games if g.period <= cutoff],
        [g for g in games if g.event_start >= cutoff],
    )


def elite_losses(training, test):
    def published(g):
        return abs(g.published_white - g.published_black) / 100

    def simulated(g):
        return abs(g.simulated_white - g.simulated_black) / 100

    base = mean(g.score_white == 0.5 for g in training)
    pub = draw_curve((published(g), g.score_white) for g in training)
    sim = draw_curve((simulated(g), g.score_white) for g in training)
    return [
        EliteLoss(
            g.event_id,
            brier(base, g.score_white),
            brier(pub(published(g)), g.score_white),
            brier(sim(simulated(g)), g.score_white),
        )
        for g in test
    ]


def show_rates(gap_scores):
    pairs = list(gap_scores)
    print(f"{sum(y == 0.5 for _, y in pairs):,} draws in {len(pairs):,} games")
    for lo, hi in [(0, 49), (50, 99), (100, 199), (200, 299), (300, 400)]:
        outcomes = [y for gap, y in pairs if lo <= gap <= hi]
        if outcomes:
            draws = outcomes.count(0.5)
            print(
                f"{lo:3}-{hi:<3}  {draws:>6,} / {len(outcomes):>6,}  {draws / len(outcomes):.2%}"
            )


def report(losses, comparisons):
    print(
        f"Test set of {len(losses):,} games in {len({r.event_id for r in losses}):,} groups"
    )
    base = mean(r.constant for r in losses)
    for name in losses[0]._fields[1:]:
        score = mean(getattr(r, name) for r in losses)
        print(
            f"{name:12} Brier {score:.6f}   reduction vs constant {1 - score / base:+.2%}"
        )
    for left, right in comparisons:
        t = paired_test(losses, left, right)
        print(
            f"{left} minus {right}  {t.difference:+.6f}  "
            f"95% interval [{t.lower:+.6f}, {t.upper:+.6f}]  p = {t.p:.3g}"
        )


def main():
    training, test = split(list(sample("broadcasts")))
    print(
        f"Broadcasts, {len(training):,} training games, {mean(g.score == 0.5 for g in training):.2%} drawn"
    )
    print("Observed in 2026")
    show_rates((g.gap, g.score) for g in test)
    losses, curves = broadcast_losses(training, test)
    print("\nEstimated chance of a draw by lower rating and absolute gap")
    print("Lower Elo   0 points   50 points   100 points")
    for b, curve in sorted(curves.items()):
        print(
            f"{band_name('broadcasts', b):11} {curve(0):8.1%} {curve(0.5):11.1%} {curve(1):12.1%}"
        )
    report(
        losses,
        [
            ("constant", "gap"),
            ("constant", "combined"),
            ("gap", "combined"),
            ("level", "combined"),
        ],
    )

    games = list(meetings())
    print("\nTop 20, observed in all years by published gap")
    show_rates(
        (abs(g.published_white - g.published_black), g.score_white) for g in games
    )
    training, test = elite_split(games)
    print(
        f"\nTop 20, {len(training)} training games, {mean(g.score_white == 0.5 for g in training):.2%} drawn"
    )
    print("Observed in 2026")
    show_rates(
        (abs(g.published_white - g.published_black), g.score_white) for g in test
    )
    report(
        elite_losses(training, test),
        [
            ("constant", "published"),
            ("constant", "simulated"),
            ("simulated", "published"),
        ],
    )


if __name__ == "__main__":
    main()
