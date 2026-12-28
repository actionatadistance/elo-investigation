"""Regression tests for the draw forecasts, separate from game points."""

import unittest
from dataclasses import replace
from statistics import mean

from compare import sample
from draws import brier, broadcast_losses, elite_losses, elite_split
from forecast import split
from paired_forecasts import meetings, paired_test


class DrawTests(unittest.TestCase):
    def test_draw_indicator_is_the_target(self):
        self.assertAlmostEqual(brier(0.7, 0.5), 0.09)
        self.assertAlmostEqual(brier(0.7, 1), 0.49)
        self.assertEqual(brier(0.7, 1), brier(0.7, 0))

    def test_broadcast_probabilities_and_scores(self):
        training, test = split(list(sample("broadcasts")))
        losses, curves = broadcast_losses(training, test)
        self.assertEqual(len(losses), 72007)
        self.assertEqual(sum(g.score == 0.5 for g in test), 27787)
        self.assertAlmostEqual(curves[2000](1), 0.3703875613)
        self.assertAlmostEqual(curves[2600](1), 0.5510465179)
        # Independently fitted binomial GLMs and paired tests in statsmodels.
        self.assertAlmostEqual(mean(r.constant for r in losses), 0.237043860115)
        self.assertAlmostEqual(mean(r.gap for r in losses), 0.229804182855)
        self.assertAlmostEqual(mean(r.level for r in losses), 0.230648663849)
        self.assertAlmostEqual(mean(r.combined for r in losses), 0.226858611975)
        gap = paired_test(losses, "constant", "gap")
        self.assertEqual(gap.df, 1382)
        self.assertAlmostEqual(gap.se, 0.00043054222, places=10)
        self.assertLess(gap.p, 0.001)
        self.assertGreater(paired_test(losses, "gap", "combined").lower, 0)
        self.assertGreater(paired_test(losses, "level", "combined").lower, 0)

    def test_cutoff_excludes_unpublished_results(self):
        late = replace(next(meetings()), event_start="2025-12-26", period="2026-02-01")
        self.assertEqual(elite_split([late]), ([], []))

    def test_held_out_top_20(self):
        training, test = elite_split(list(meetings()))
        self.assertEqual((len(training), len(test)), (672, 226))
        self.assertTrue(
            {g.event_id for g in training}.isdisjoint(g.event_id for g in test)
        )
        self.assertEqual(sum(g.score_white == 0.5 for g in test), 139)
        self.assertEqual(
            sum(abs(g.published_white - g.published_black) >= 100 for g in test), 5
        )
        losses = elite_losses(training, test)
        self.assertAlmostEqual(mean(r.constant for r in losses), 0.240253246625)
        self.assertAlmostEqual(mean(r.published for r in losses), 0.241243914383)
        self.assertAlmostEqual(mean(r.simulated for r in losses), 0.242428165524)
        published = paired_test(losses, "constant", "published")
        self.assertEqual(published.df, 24)
        self.assertAlmostEqual(published.p, 0.634831755836)
        self.assertAlmostEqual(
            paired_test(losses, "simulated", "published").p, 0.1992093011
        )


if __name__ == "__main__":
    unittest.main()
