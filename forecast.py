"""Use 2024–25 results to predict points and decisive outcomes in 2026."""

import math
from collections import defaultdict
from statistics import mean
from typing import NamedTuple

from compare import BANDS, sample
from counterfactual import expected_percent


class Logistic(NamedTuple):
    intercept: float
    slope: float

    def __call__(self, gap):
        return 1 / (1 + math.exp(-(self.intercept + self.slope * gap)))


def fit(observations):
    """Fit a logistic curve to (gap, score) pairs, allowing fractional scores."""
    # Summing over unique gaps makes each Newton step small.
    grouped = defaultdict(lambda: [0, 0])
    for x, y in observations:
        if not 0 <= y <= 1:
            raise ValueError("Scores must be between 0 and 1")
        grouped[x][0] += 1
        grouped[x][1] += y
    model = Logistic(0, 0)
    for _ in range(40):
        e0 = e1 = h00 = h01 = h11 = 0
        for x, (count, points) in grouped.items():
            p = model(x)
            error = points - count * p
            curvature = count * p * (1 - p)
            e0 += error
            e1 += error * x
            h00 += curvature
            h01 += curvature * x
            h11 += curvature * x * x
        det = h00 * h11 - h01 * h01
        if det <= 0:
            raise ValueError("Insufficient variation to fit a logistic curve")
        a = (h11 * e0 - h01 * e1) / det
        b = (h00 * e1 - h01 * e0) / det
        model = Logistic(model.intercept + a, model.slope + b)
        if max(abs(a), abs(b)) < 1e-10:
            return model
    raise ValueError("No finite logistic fit found")


class Models(NamedTuple):
    points: Logistic
    draw: Logistic
    decisive: Logistic

    def predict(self, game):
        """All forecasts are from White's perspective, including the FIDE table."""
        gap = game.white - game.black
        x = gap / 100
        d = self.draw(abs(x))
        q = self.decisive(x)
        return {
            "FIDE table": expected_percent(gap) / 100,
            "Direct points": self.points(x),
            "Draws + decisions": d / 2 + (1 - d) * q,
            "Decisions alone": q,
        }


def draw_curve(observations):
    """Fit P(draw) from (rating difference in hundreds, White's points) pairs."""
    return fit((abs(x), y == 0.5) for x, y in observations)


def train(games):
    observations = [((g.white - g.black) / 100, g.score) for g in games]
    return Models(
        fit(observations),
        draw_curve(observations),
        fit((x, y) for x, y in observations if y != 0.5),
    )


def band(game):
    return max(b for b in BANDS["broadcasts"] if game.lower >= b)


def split(games):
    """Use separate broadcasts and a rating range where caps do not matter."""
    training = [g for g in games if g.month < "2026" and g.gap <= 400]
    previous = {g.broadcast for g in games if g.month < "2026"}
    held_out = [
        g
        for g in games
        if g.month >= "2026" and g.gap <= 400 and g.broadcast not in previous
    ]
    return training, held_out


def compare_models(test, models):
    """Mean squared errors. Cluster the paired point-error difference by broadcast."""
    losses = defaultdict(list)
    decisive_losses = defaultdict(list)
    clusters = defaultdict(list)
    for g in test:
        estimates = models[band(g)].predict(g)
        for key, p in estimates.items():
            error = (p - g.score) ** 2
            losses[key].append(error)
            if g.score != 0.5:
                decisive_losses[key].append(error)
        clusters[g.broadcast].append(
            losses["Draws + decisions"][-1] - losses["Direct points"][-1]
        )
    print(
        f"{len(test):,} test games, {len(decisive_losses['Direct points']):,} decisive, {len(clusters):,} broadcasts"
    )
    print("Mean squared error    All games   Decisive games")
    for key, values in losses.items():
        print(f"{key:20} {mean(values):>10.6f} {mean(decisive_losses[key]):>16.6f}")
    # This interval conditions on the 2024–25 fits and treats test broadcasts as independent.
    delta = mean(losses["Draws + decisions"]) - mean(losses["Direct points"])
    variance = sum(
        (sum(errors) - len(errors) * delta) ** 2 for errors in clusters.values()
    )
    n = len(clusters)
    se = math.sqrt(variance * n / (n - 1)) / len(test)
    print(
        f"Draws + decisions minus direct, all games: {delta:+.6f}  (approx. 95% interval {delta - 1.96 * se:+.6f} to {delta + 1.96 * se:+.6f})"
    )


def main():
    training, test = split(list(sample("broadcasts")))
    grouped = defaultdict(list)
    for game in training:
        grouped[band(game)].append(game)
    models = {b: train(games) for b, games in grouped.items()}
    print(f"2024-25 training set: {len(training):,} games\n")
    for label, games in (
        ("2026, all bands", test),
        ("2026, both players 2600+", [g for g in test if g.lower >= 2600]),
    ):
        print(label)
        compare_models(games, models)
        print()


if __name__ == "__main__":
    main()
