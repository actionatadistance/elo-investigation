"""The endpoint is a result of the replay, held fixed on every scoring row."""

import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO

from counterfactual import DATA, expected_percent
from final_ratings import draw_models, rescore, summaries, summarize, write_csv
from top20 import FIDE_START, FIRST, LAST, players, rating_lists, results

KEYMER = 12940690
CARLSEN = 1503014
JANUARY = "2026-01-01"


class FinalRatingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lists = rating_lists()
        cls.sample = results()
        cls.names = {p.fide_id: p.display for p in players()}
        cls.rows = list(rescore(cls.sample, cls.lists, FIDE_START, LAST))

    def test_same_records_and_original_expectations(self):
        # Include late reports, uncapped opponents and inactive end months.
        self.assertEqual(len(self.rows), 6265)
        self.assertEqual(sum(r.game.start < FIDE_START for r in self.rows), 10)
        self.assertEqual(
            Counter((r.player, r.game) for r in self.rows),
            Counter(
                (p, g)
                for p, gs in self.sample.items()
                for g in gs
                if FIDE_START < g.period <= LAST
            ),
        )
        for r in self.rows:
            self.assertEqual(r.estimates.event_published, r.game.expected)
            self.assertEqual(set(r.opponents), {r.game.opponent_rating})
            self.assertEqual(r.ratings.final_published, self.lists[r.player][LAST])
        keymer = [r for r in self.rows if r.player == KEYMER]
        self.assertEqual({r.ratings.final_simulated for r in keymer}, {2786})
        self.assertEqual(summarize(keymer)["final_simulated_points"], 284.68)
        full = list(rescore(self.sample, self.lists, FIRST, LAST))
        self.assertEqual(len(full), 13714)
        carlsen = [r for r in full if r.player == CARLSEN]
        self.assertEqual({r.ratings.final_simulated for r in carlsen}, {2963})
        self.assertEqual(summarize(carlsen)["final_simulated_points"], 405.70)

    def test_keymer_reset(self):
        rows = list(rescore(self.sample, self.lists, JANUARY, LAST))
        keymer = [r for r in rows if r.player == KEYMER]
        self.assertEqual(len(keymer), 79)
        self.assertEqual({r.ratings.final_simulated for r in keymer}, {2763})
        for r in keymer:
            self.assertEqual(
                r.estimates.final_simulated,
                expected_percent(2763 - r.game.opponent_rating),
            )
        metrics = summarize(keymer)
        self.assertEqual((metrics["draws"], metrics["points"]), (44, 41))
        self.assertEqual(metrics["event_published_points"], 43.52)
        self.assertEqual(metrics["event_simulated_points"], 44.13)
        self.assertEqual(metrics["final_published_points"], 41.77)
        self.assertEqual(metrics["final_simulated_points"], 43.17)
        earlier = [
            r for r in self.rows if r.player == KEYMER and r.game.period > JANUARY
        ]
        self.assertEqual(summarize(earlier)["final_simulated_points"], 45.61)
        per_player = [
            r
            for r in summaries(rows, self.names)
            if r["outcome"] == "all" and r["fide_id"]
        ]
        self.assertEqual(
            sum(
                r["final_published_mse"] < r["final_simulated_mse"] for r in per_player
            ),
            12,
        )
        self.assertEqual(
            sum(
                r["final_published_mse"] == r["final_simulated_mse"] for r in per_player
            ),
            2,
        )

    def test_both_players_get_their_own_endpoint(self):
        rows = list(rescore(self.sample, self.lists, FIDE_START, LAST, peers=True))
        self.assertEqual(len(rows), 1796)
        white = Counter(
            (
                r.player,
                r.game.peer,
                r.game.event,
                r.game.score,
                r.ratings,
                r.opponents,
                r.estimates,
            )
            for r in rows
            if r.game.color == "white"
        )
        black = Counter(
            (
                r.game.peer,
                r.player,
                r.game.event,
                1 - r.game.score,
                r.opponents,
                r.ratings,
                tuple(100 - x for x in r.estimates),
            )
            for r in rows
            if r.game.color == "black"
        )
        self.assertEqual(white, black)
        pooled = next(summaries(rows, self.names, True))
        self.assertEqual(pooled["games"], 898)
        for field, val in [
            ("event_published_mse", 0.085117),
            ("event_simulated_mse", 0.087455),
            ("final_published_mse", 0.083494),
            ("final_simulated_mse", 0.084835),
        ]:
            self.assertAlmostEqual(pooled[field], val, places=6)

    def test_equal_weight_and_custom_end(self):
        for peers in (True, False):
            rows = list(
                rescore(
                    self.sample, self.lists, FIDE_START, "2024-07-01", 1, peers=peers
                )
            )
            for r in rows:
                self.assertEqual(
                    r.ratings.final_published, self.lists[r.player]["2024-07-01"]
                )
                self.assertEqual(
                    r.estimates.final_published, r.estimates.final_simulated
                )
                self.assertEqual(
                    r.estimates.event_published, r.estimates.event_simulated
                )

    def test_csv_and_draw_check(self):
        out = StringIO()
        with redirect_stdout(out):
            write_csv(
                summaries(
                    self.rows,
                    self.names,
                    curves=draw_models(self.sample, self.lists, 0, False),
                )
            )
        self.assertEqual(out.getvalue(), (DATA / "final_ratings.csv").read_text())
        curves = draw_models(self.sample, self.lists, 0, True)
        recent = [
            r
            for r in rescore(self.sample, self.lists, FIDE_START, LAST, peers=True)
            if r.game.color == "white" and r.game.period > JANUARY
        ]
        metrics = summarize(recent, curves)
        for name, expected in [
            ("event_published_brier", 0.241244),
            ("event_simulated_brier", 0.242428),
            ("final_published_brier", 0.242685),
            ("final_simulated_brier", 0.242729),
        ]:
            self.assertAlmostEqual(metrics[name], expected, places=6)
        personal = summarize(self.rows, draw_models(self.sample, self.lists, 0, False))
        self.assertAlmostEqual(personal["final_published_draws"], 3276.28, places=2)
        self.assertAlmostEqual(personal["final_simulated_draws"], 3065.25, places=2)


if __name__ == "__main__":
    unittest.main()
