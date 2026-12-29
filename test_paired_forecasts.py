"""Check the 898-game comparison and the uncertainty calculations offline."""

import math
import unittest
from collections import Counter
from dataclasses import asdict, replace
from statistics import mean

from counterfactual import expected_percent, rows
from paired_forecasts import (
    critical_95,
    meetings,
    paired_test,
    player_totals,
    sign_flips,
    two_sided_t,
)
from top20 import FIDE_START, results


class PairedForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games = list(meetings())

    def test_inputs_match_other_side_and_saved_histories(self):
        actual = Counter()
        histories = {
            (int(r["fide_id"]), r["period"]): int(r["simulated"])
            for r in rows("top20_fide_history.csv")
        }
        for pid, gs in results().items():
            for g in gs:
                if g.peer and g.color == "black" and g.start >= FIDE_START:
                    self.assertIsNone(g.twic_game)
                    date = g.start[:7] + "-01"
                    true = (g.expected / 100 - g.score) ** 2
                    simulated = histories[pid, date] - histories[g.peer, date]
                    alt = (expected_percent(simulated) / 100 - g.score) ** 2
                    actual[
                        g.event, g.peer, pid, 1 - g.score, round(true, 4), round(alt, 4)
                    ] += 1
        # Keep repeat meetings, even when the results are identical.
        self.assertEqual(
            actual,
            Counter(
                (
                    g.event_id,
                    g.white_id,
                    g.black_id,
                    g.score_white,
                    g.published_loss,
                    g.simulated_loss,
                )
                for g in self.games
            ),
        )
        self.assertEqual(
            list(rows("paired_forecasts.csv")),
            [{k: str(v) for k, v in asdict(g).items()} for g in self.games],
        )

    def test_published_simulated_and_mixed(self):
        self.assertEqual(len(self.games), 898)
        self.assertEqual(len({g.event_id for g in self.games}), 120)
        self.assertEqual(len({g.pair for g in self.games}), 153)
        self.assertEqual(sum(g.score_white == 0.5 for g in self.games), 592)
        self.assertAlmostEqual(
            mean(g.published_loss for g in self.games), 0.08511703786
        )
        self.assertAlmostEqual(
            mean(g.simulated_loss for g in self.games), 0.08745545657
        )
        self.assertAlmostEqual(mean(g.mixed_loss for g in self.games), 0.08969315145)
        totals, _ = player_totals(self.games)
        self.assertEqual(len(totals), 20)
        self.assertEqual(sum(v > 0 for v in totals.values()), 18)
        # Each game contributes its error difference to two player totals.
        total = math.fsum(g.simulated_loss - g.published_loss for g in self.games)
        self.assertEqual(sum(totals.values()), round(2 * 10_000 * total))

    def test_student_t_against_closed_forms(self):
        for t in (0, 1, 4, 10):
            self.assertAlmostEqual(
                two_sided_t(-t, 1), 1 - 2 * math.atan(t) / math.pi, places=11
            )
            self.assertAlmostEqual(
                two_sided_t(t, 2), 1 - t / math.sqrt(2 + t * t), places=11
            )
        self.assertAlmostEqual(critical_95(19), 2.0930240544, places=8)

    def test_many_clusters_and_small_tail(self):
        # Cross-check against 2 * scipy.stats.t.sf(21, 15000).
        self.assertAlmostEqual(
            two_sided_t(21, 15000) / 1.59881093460105e-96, 1, places=7
        )

    def test_clustered_results(self):
        # Reference values from intercept-only OLS in statsmodels with cluster
        # correction, t reference, and a separate fit for each set of groups.
        x = paired_test(self.games)
        self.assertEqual((x.n, x.df), (898, 119))
        self.assertAlmostEqual(x.difference, 0.00233841870824, places=12)
        self.assertAlmostEqual(x.se, 0.0006612538, places=10)
        self.assertAlmostEqual(x.p, 0.0005791452824, places=10)
        self.assertAlmostEqual(x.lower, 0.0010290702, places=9)
        self.assertAlmostEqual(x.upper, 0.0036477672, places=9)
        self.assertAlmostEqual(
            paired_test(self.games, group="pair").p, 0.00641585795, places=9
        )
        self.assertAlmostEqual(
            paired_test(self.games, group="player").p, 0.084185977, places=8
        )
        self.assertAlmostEqual(
            paired_test(self.games, "mixed_loss", "simulated_loss").p,
            5.385632936e-6,
            places=12,
        )
        decisions = [g for g in self.games if g.score_white != 0.5]
        self.assertAlmostEqual(paired_test(decisions).p, 0.511539688, places=8)
        reversed_test = paired_test(self.games, "published_loss", "simulated_loss")
        self.assertAlmostEqual(x.p, reversed_test.p)
        self.assertAlmostEqual(x.lower, -reversed_test.upper)

    def test_sign_flip_unit_is_whole_event(self):
        game = replace(self.games[0], published_loss=0, simulated_loss=0.01)
        self.assertEqual(sign_flips([game, game], 100), (1, 1))
        # Two equal-sized events favoring the same model yield both extreme
        # totals when their signs match, with probability one half.
        toy = [game, replace(game, event_id="second")]
        for p in sign_flips(toy, 10000):
            self.assertAlmostEqual(p, 0.5, delta=0.02)
        with self.assertRaises(ValueError):
            paired_test([game])
        with self.assertRaises(ValueError):
            sign_flips(toy, 0)


if __name__ == "__main__":
    unittest.main()
