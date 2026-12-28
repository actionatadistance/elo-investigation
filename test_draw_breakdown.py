"""Check the game contributions and annual splits against the published study."""

import csv
import unittest
from io import StringIO

from counterfactual import DATA
from draw_breakdown import gap_group, group_rows, total, write_games
from draws import elite_forecasts, elite_split
from paired_forecasts import meetings
from top20 import players


class BreakdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games = list(meetings())
        cls.rows = elite_forecasts(*elite_split(cls.games))

    def test_published_forecast_table(self):
        out = StringIO()
        write_games(self.rows, {p.fide_id: p.display for p in players()}, out)
        self.assertEqual(out.getvalue(), (DATA / "draw_forecasts.csv").read_text())
        saved = list(csv.DictReader(StringIO(out.getvalue())))
        self.assertEqual(len(saved), 226)
        for rec in saved:
            y = float(rec["score_white"]) == 0.5
            p = float(rec["published_p_draw"])
            s = float(rec["simulated_p_draw"])
            self.assertGreater(min(p, s), 0.6)
            self.assertAlmostEqual(
                float(rec["published_advantage"]),
                (s - y) ** 2 - (p - y) ** 2,
                places=10,
            )

    def test_contributions_are_additive(self):
        groups = group_rows(self.rows, lambda g: [gap_group(g)])
        self.assertEqual(sorted(map(len, groups.values())), [46, 48, 132])
        self.assertAlmostEqual(
            sum(total(rows) for rows in groups.values()), total(self.rows)
        )
        focus = groups["Under 50, simulation narrowed"]
        drawn = [r for r in focus if r.game.score_white == 0.5]
        self.assertEqual(len(drawn), 23)
        self.assertAlmostEqual(total(drawn), -0.319139, places=5)
        self.assertAlmostEqual(total(focus), 0.479036139, places=6)
        self.assertAlmostEqual(total(self.rows), 0.2676407578694)
        self.assertEqual(sum(12940690 in r.game.pair for r in focus), 13)

    def test_leave_out_groups(self):
        by_player = group_rows(self.rows, lambda g: g.pair)
        self.assertEqual(len(by_player), 18)
        self.assertAlmostEqual(
            sum(total(g) for g in by_player.values()), 2 * total(self.rows)
        )
        flips = [k for k, rows in by_player.items() if total(rows) > total(self.rows)]
        self.assertEqual(flips, [12940690])  # Keymer
        for key in (lambda g: [g.event_id], lambda g: [g.pair]):
            groups = group_rows(self.rows, key)
            self.assertLess(max(map(total, groups.values())), total(self.rows))

    def test_annual_checks_only_use_earlier_data(self):
        pooled = []
        for year, n in enumerate([129, 197, 149, 161, 226], 2022):
            training, test = elite_split(self.games, year)
            self.assertEqual(len(test), n)
            self.assertLessEqual(max(g.period for g in training), f"{year}-01-01")
            self.assertTrue(
                {g.event_id for g in training}.isdisjoint(g.event_id for g in test)
            )
            self.assertTrue(all(g.event_start[:4] == str(year) for g in test))
            pooled.extend(elite_forecasts(training, test))
        self.assertCountEqual(
            [r.game for r in pooled],
            [g for g in self.games if g.event_start >= "2022-01-01"],
        )
        self.assertAlmostEqual(total(pooled) / len(pooled), -0.0000641583883, places=11)


if __name__ == "__main__":
    unittest.main()
