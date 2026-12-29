"""Check that each player faces the correct pool without seeing later results."""

import unittest

from compare import Game
from pool_replay import (
    Observation,
    calibrate,
    next_year,
    observations,
    outcomes,
    replay,
)
from sample_replay import Match


def game(month="2024-01", score=1, *, pair=(1, 2), elo=(2400, 2400), k=40, event=1):
    return Match(Game(month, event, *elo, score), month, *pair, k, k)


class JointReplay(unittest.TestCase):
    def test_all_updates_use_the_same_month_opening(self):
        a = game()
        b = game("2024-02", elo=(2900, 2100))
        pool = replay([b, a, a, a])
        # Three wins at even odds give +60. A 120-point lead next month
        # gives a further 40 * (1 - 0.66), rounded to +14.
        self.assertEqual(pool[1].counting, 2474)
        self.assertEqual(pool[2].ignoring, 2326)
        self.assertEqual(pool[1].games, 4)
        self.assertEqual(pool, replay([a, a, a, game("2024-02")]))
        self.assertEqual(pool[1].counting, pool[1].ignoring)

    def test_draw_changes_next_opponents_rating_only_in_the_pool_counting_it(self):
        draw = game(score=0.5, elo=(2600, 2200))
        next_game = game("2024-02", pair=(2, 3), elo=(2600, 2200))
        pool = replay([draw, next_game])
        self.assertEqual((pool[1].counting, pool[1].ignoring), (2583, 2600))
        # The third player faces 2217 or 2200. Both use their own 2200 seed.
        self.assertEqual((pool[3].counting, pool[3].ignoring), (2181, 2180))
        self.assertEqual((pool[2].counting, pool[2].ignoring), (2236, 2220))

    def test_shared_k_choices_and_equal_seed(self):
        games = [game(score=0.5), game("2024-02", k=10)]
        for rule, expected in (
            ("listed", 2405),
            ("entry", 2420),
            ("constant", 2410),
            ("equal", 2310),
        ):
            player = replay(games, rule)[1]
            self.assertEqual((player.counting, player.ignoring), (expected, expected))
        with self.assertRaises(ValueError):
            replay(games, "unknown")

    def test_frozen_forecasts_ignore_later_ratings_and_common_offset(self):
        pool = replay([game()])
        matches = [
            game("2026-03"),
            game("2026-04", score=0, elo=(2700, 2800)),
            game(pair=(1, 3)),
        ]
        obs = list(observations(matches, pool))
        self.assertEqual([o.gaps for o in obs], [(40, 40), (40, 40)])
        shifted = {p: v._replace(ignoring=v.ignoring + 100) for p, v in pool.items()}
        self.assertEqual(list(observations(matches, shifted)), obs)

    def test_split_disjoint_events_without_a_published_gap_cut(self):
        before = game()
        shared = game("2025-01")
        wide = game("2025-02", event=2, elo=(2700, 2100))
        stale = wide._replace(period="2024-12")
        future = game("2026-01", event=3)
        self.assertEqual(
            next_year([before, shared, stale, wide, wide, future], 2025),
            ([before], [wide, wide]),
        )

    def test_separate_calibration_absorbs_a_change_of_units(self):
        examples = [
            Observation(
                1,
                (1, 2),
                score if sign == 1 else 1 - score,
                (sign * 100, sign * 200),
                False,
            )
            for sign in (1, -1)
            for score in (1, 1, 1, 0, 0.5, 0.5)
        ]
        curves = calibrate(examples)
        for point, win, x in zip(*curves, (1, 2), strict=True):
            self.assertAlmostEqual(point(x), 2 / 3)
            self.assertAlmostEqual(win(x), 3 / 4)
        errors = dict(outcomes(examples[0], curves))
        self.assertAlmostEqual(errors["decisive_win_brier"].ignoring, 1 / 16)
        self.assertAlmostEqual(errors["calibrated_points_mse"].counting, 1 / 9)
        self.assertNotIn("decisive_win_brier", dict(outcomes(examples[4], curves)))


if __name__ == "__main__":
    unittest.main()
