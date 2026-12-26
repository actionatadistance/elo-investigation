"""Regression tests for the matched comparison and held-out predictions."""

import math
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO

from compare import (
    BANDS,
    Game,
    groups,
    matched_differences,
    rates,
    record,
    sample,
    standardized,
    strata,
)
from forecast import Logistic, Models, band, compare_models, fit, split, train


class ComparisonTests(unittest.TestCase):
    def test_favorite_perspective(self):
        games = [
            Game("2025-02", 1, 2400, 2500, 0),
            Game("2025-02", 2, 2500, 2400, 1),
            Game("2025-02", 3, 2500, 2400, 0.5),
        ]
        self.assertEqual(record(games), (2, 1, 0))
        self.assertEqual(rates(*record(games)), (1 / 3, 1, 5 / 6))
        self.assertIsNone(rates(0, 2, 0).decisive)
        with self.assertRaises(ValueError):
            _ = Game("2025-01", 1, 2500, 2500, 0).favorite_score

    def test_standardize_before_conditioning(self):
        # One color has only draws. It still gets half the total weight.
        games = [Game("2025-01", 1, 2400, 2500, 0.5)] * 3 + [
            Game("2025-02", 2, 2500, 2400, 1)
        ]
        cells = strata(games)
        self.assertEqual(rates(*record(games)).draws, 0.75)
        self.assertEqual(standardized(cells), (0.5, 1, 0.75))
        self.assertEqual(standardized(cells, {1: 2, 2: 1}), (0.5, 1, 0.75))
        # A broadcast common to both groups must get the same weight.
        cells[100, False].append((2, 0))
        for _, estimate, low, high in matched_differences(cells, cells, 40):
            self.assertEqual((estimate, low, high), (0, 0, 0))
        with self.assertRaises(ValueError):
            list(matched_differences(cells, {}, 40))

    def test_online_sample_is_separate(self):
        online = list(sample("online"))
        self.assertEqual(len(online), 13265)
        self.assertEqual(sum(g.score == 0.5 for g in online), 744)
        self.assertTrue(all(g.month == "2026-11" and not g.broadcast for g in online))
        selected = [g for g in online if 75 <= g.gap <= 124]
        self.assertEqual(record(selected), (1443, 147, 965))

    def test_matched_sample(self):
        bands = groups("broadcasts", 75, 124)
        self.assertEqual(
            [len(g) for g in bands.values()], [14049, 17110, 5970, 2488, 789]
        )
        self.assertEqual(record(bands[2600]), (243, 456, 90))
        for games in bands.values():
            self.assertEqual(len(strata(games)), 100)
        top = standardized(strata(bands[2600]))
        self.assertAlmostEqual(top.draws, 0.5638, places=4)
        self.assertAlmostEqual(top.decisive, 0.7405, places=4)
        self.assertAlmostEqual(top.points, 0.6049, places=4)


class ForecastTests(unittest.TestCase):
    def test_curve_and_draw_probability(self):
        model = fit([(-1, 0.25), (0, 0.5), (1, 0.75)])
        self.assertAlmostEqual(model.intercept, 0)
        self.assertAlmostEqual(model.slope, math.log(3))
        with self.assertRaises(ValueError):
            fit([(1, 0), (1, 1)])
        game = Game("2026-05", 1, 2700, 2600, 0.5)
        estimates = Models(model, Logistic(0, 0), model).predict(game)
        self.assertAlmostEqual(estimates["Decisions alone"], 0.75)
        self.assertAlmostEqual(estimates["Draws + decisions"], 0.625)
        self.assertEqual(estimates["FIDE table"], 0.64)

    def test_split_omits_crossover_broadcasts_and_large_gaps(self):
        a = Game("2025-12", 1, 2600, 2200, 0)
        b = Game("2026-01", 1, 2500, 2600, 0)
        c = Game("2026-01", 2, 2601, 2200, 0)
        d = Game("2026-01", 3, 2600, 2500, 0)
        self.assertEqual(split([a, b, c, d]), ([a], [d]))

    def test_broadcast_totals_and_predictions(self):
        games = list(sample("broadcasts"))
        self.assertEqual(
            Counter(g.score for g in games), {1: 69318, 0.5: 76264, 0: 51860}
        )
        self.assertEqual(min(g.lower for g in games), 2000)
        self.assertEqual(len({g.broadcast for g in games}), 3591)
        training, test = split(games)
        self.assertEqual((len(training), len(test)), (117423, 72007))
        self.assertTrue(
            {g.broadcast for g in training}.isdisjoint(g.broadcast for g in test)
        )
        fits = {
            b: train([g for g in training if band(g) == b]) for b in BANDS["broadcasts"]
        }
        report = StringIO()
        with redirect_stdout(report):
            compare_models(test, fits)
        for error in ["0.123159", "0.120462", "0.120504", "0.128399", "0.172526"]:
            self.assertIn(error, report.getvalue())


if __name__ == "__main__":
    unittest.main()
