"""Checks against the original reports, the FIDE chart and limiting cases."""

import math
import unittest
from collections import Counter
from decimal import Decimal
from itertools import groupby

from counterfactual import (
    Game,
    as_of,
    event_change,
    expected_percent,
    load_sample,
    performance,
    published_ratings,
    replay,
    rounded_change,
    rows,
)


class PerformanceTests(unittest.TestCase):
    def test_constant_opponents(self):
        games = [(2700, 1)] * 8 + [(2700, 0)] * 2 + [(2700, 0.5)] * 10
        self.assertAlmostEqual(performance(games), 2700 + 400 * math.log10(13 / 7))
        self.assertAlmostEqual(performance(games, 0), 2700 + 400 * math.log10(4))

    def test_symmetric_opponents(self):
        self.assertAlmostEqual(performance([(2600, 0.5), (2800, 0.5)]), 2700)

    def test_no_finite_solution(self):
        self.assertIsNone(performance([(2800, 0.5)], 0))
        self.assertEqual(performance([(2800, 1)]), math.inf)
        self.assertEqual(performance([(2800, 0)]), -math.inf)
        with self.assertRaises(ValueError):
            performance([(2800, 0.7)])
        for invalid in (-0.1, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                performance([], invalid)
            with self.assertRaises(ValueError):
                replay([], invalid)


class ReplayTests(unittest.TestCase):
    def test_table(self):
        for gap, higher in [
            (0, 50),
            (3, 50),
            (4, 51),
            (100, 64),
            (400, 92),
            (735, 99),
            (736, 100),
        ]:
            self.assertEqual(expected_percent(gap), higher)
            self.assertEqual(expected_percent(-gap), 100 - higher)

    def test_caps_and_excluded_draws(self):
        for date, delta in [
            ("2021-01-01", "1.6"),
            ("2022-01-01", "1.0"),
            ("2024-03-01", "1.6"),
            ("2025-10-01", "0.3"),
        ]:
            games = [Game("", "", date, r, 1) for r in (2100, 2200)]
            self.assertEqual(event_change(games, 2800, 1), Decimal(delta))
        games = [Game("", "", "2023-09-01", r, s) for r, s in [(2100, 0.5), (2200, 1)]]
        self.assertEqual(event_change(games, 2800, 0), Decimal("0.8"))
        self.assertEqual(event_change(games[:1], 2800, 0), Decimal(0))

    def test_all_game_inputs_match_the_lists(self):
        sample = load_sample()
        reported = list(rows("carlsen.csv")) + list(rows("carlsen_2026.csv"))
        self.assertEqual(len(sample), 512)
        self.assertEqual(len({g.event for g in sample}), 62)
        self.assertEqual(
            {g.event for g in sample if g.start.startswith("2026")},
            {"464445", "478622", "504998", "505880"},
        )
        self.assertEqual(
            Counter(g.period for g in sample),
            {r["period"]: int(r["games"]) for r in rows("published.csv")},
        )
        self.assertEqual(Counter(g.score for g in sample), {1: 194, 0.5: 287, 0: 31})
        published = published_ratings()
        restored = 0
        for row, game in zip(reported, sample, strict=True):
            actual = as_of(published, game.start)
            self.assertEqual(actual, int(row["rating"]))
            used = int(row["opponent_rating_used"])
            self.assertEqual(
                Decimal(row["expected"]) * 100, expected_percent(actual - used)
            )
            if int(row["capped"]):
                self.assertLess(game.opponent_rating, used)
                self.assertEqual(actual - used, 400)
                restored += 1
            else:
                self.assertEqual(game.opponent_rating, used)
        self.assertEqual(restored, 11)
        for _, group in groupby(
            zip(reported, sample, strict=True), key=lambda pair: pair[1].event
        ):
            records, games = zip(*group)
            change = event_change(games, int(records[0]["rating"]), 1)
            self.assertEqual(
                change,
                10 * sum(Decimal(r["score"]) - Decimal(r["expected"]) for r in records),
            )

    def test_baseline_versus_published(self):
        published = published_ratings()
        path = replay(load_sample(), 1)
        self.assertEqual(path, published)
        self.assertEqual(path["2018-07-01"], 2842)
        self.assertEqual(path["2026-12-01"], 2804)

    def test_2018_rounding_transition_outside_the_cohort(self):
        cohort = {g["fide_id"] for g in rows("top20.csv")}
        counts = Counter()
        for row in rows("rounding_2018.csv"):
            t = row["period"]
            self.assertNotIn(row["fide_id"], cohort)
            own = int(row["opening"])
            opponents = list(map(int, row["opponent_ratings"].split()))
            self.assertEqual(len(opponents), int(row["games"]))
            expected = sum(expected_percent(own - r) for r in opponents)
            change = (Decimal(row["points"]) * 100 - expected) / 10
            self.assertEqual(abs(change) % 1, Decimal("0.5"))
            self.assertEqual(own + rounded_change(t, change), int(row["published"]))
            counts[t, change < 0] += 1
        for t in ("2018-08-01", "2018-09-01"):
            self.assertEqual(counts[t, True], 6)
            self.assertEqual(counts[t, False], 9)
        self.assertEqual(rounded_change("2018-08-01", Decimal("-0.5")), 0)
        self.assertEqual(rounded_change("2018-09-01", Decimal("-0.5")), -1)
        self.assertEqual(rounded_change("2018-08-01", Decimal("-0.51")), -1)

    def test_counterfactual(self):
        games = load_sample()
        path = replay(games, 0)
        self.assertEqual(path["2025-12-01"], 3001)
        self.assertEqual(path["2026-07-01"], 2970)
        self.assertEqual(path["2026-12-01"], 2963)
        self.assertEqual(max(path.values()), 3031)
        self.assertEqual(max(path, key=path.get), "2022-09-01")
        self.assertEqual(replay(games, 0.5)["2026-12-01"], 2848)
        sample = [(g.opponent_rating, g.score) for g in games if g.start < "2026"]
        self.assertAlmostEqual(performance(sample, 0), 3048.8214, places=4)
        self.assertAlmostEqual(performance(sample, 1), 2845.5396, places=4)

    def test_restart_and_overlap(self):
        # Norway begins in May, before Sigeman appears on the June list.
        games = [g for g in load_sample() if g.start >= "2026"]
        path = replay(games, 1, "2026-01-01")
        self.assertEqual(list(path.values()), [2840, 2841, 2823, 2804])
        self.assertEqual(as_of(path, "2026-05-25"), 2840)
        self.assertEqual(replay(games, 0, "2026-01-01")["2026-12-01"], 2825)


if __name__ == "__main__":
    unittest.main()
