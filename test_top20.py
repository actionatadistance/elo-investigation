"""Offline checks for the roster, individual replays and displayed results."""

import csv
import gzip
import unittest
from collections import Counter
from decimal import Decimal
from itertools import groupby
from xml.etree import ElementTree

from build_tracker import ROOT, build_data, embed, gap_chart, prefixes, preview
from counterfactual import (
    DATA,
    Game,
    as_of,
    event_change,
    expected_percent,
    load_sample,
    replay,
    rows,
)
from extract_twic import selected
from fetch_top20 import check_peers
from top20 import (
    FIDE_START,
    FIRST,
    LAST,
    REPLAY_START,
    effects,
    monthly,
    period_games,
    players,
    rating_lists,
    results,
)


class CohortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.roster = players()
        cls.sample = results()
        cls.lists = rating_lists()
        cls.history = list(
            monthly(cls.roster, cls.sample, cls.lists, REPLAY_START, LAST)
        )

    def test_complete_roster_and_charts(self):
        self.assertEqual([p.rank for p in self.roster], list(range(1, 21)))
        self.assertEqual(len(self.lists), 20)
        self.assertEqual(len(list(rows("top20_lists.csv"))), 20 * 132)
        months = {
            f"{year}-{month:02}-01"
            for year in range(2016, 2027)
            for month in range(1, 13)
        }
        for player in self.roster:
            ratings = self.lists[player.fide_id]
            self.assertEqual(set(ratings), months)
            self.assertEqual(ratings[LAST], player.published)
        self.assertEqual(min(months), FIRST)
        self.assertEqual(
            sum(
                int(r["games"]) for r in rows("top20_lists.csv") if r["period"] > FIRST
            ),
            13714,
        )

    def test_counts_and_reciprocal_games(self):
        expected = Counter(
            {
                (int(r["fide_id"]), r["period"]): int(r["games"])
                for r in rows("top20_lists.csv")
                if r["period"] > REPLAY_START
            }
        )
        actual = Counter((pid, g.period) for pid, gs in self.sample.items() for g in gs)
        self.assertEqual(actual, expected)
        pairs = Counter(
            (g.period, pid, g.peer, g.score)
            for pid, games in self.sample.items()
            for g in games
            if g.peer
        )
        self.assertEqual(sum(pairs.values()), 2908)
        for (t, a, b, x), n in pairs.items():
            self.assertEqual(pairs[t, b, a, 1 - x], n)
        with gzip.open(DATA / "top20_games.csv.gz", "rt", encoding="ascii") as f:
            records = list(csv.DictReader(f))
        check_peers(records)
        paired = next(r for r in records if r["peer_id"])
        paired["color"] = "black" if paired["color"] == "white" else "white"
        with self.assertRaisesRegex(ValueError, "Unpaired result"):
            check_peers(records)
        with self.assertRaises(ValueError):
            period_games({1503014: []}, REPLAY_START, LAST)

    def test_tournament_archive_selection(self):
        manifest = Counter(
            (int(r["fide_id"]), r["period"], number)
            for number, entries in selected().items()
            for r in entries
        )
        self.assertEqual(len(manifest), 4934)
        self.assertEqual(max(manifest.values()), 1)
        found = Counter(
            (pid, g.period, g.twic_game)
            for pid, gs in self.sample.items()
            for g in gs
            if g.twic_game
        )
        self.assertEqual(found, manifest)
        self.assertFalse(any(g.twic_game for g in self.sample[1503014]))
        for gs in self.sample.values():
            for _, month in groupby(gs, key=lambda g: g.period):
                self.assertEqual(len({bool(g.twic_game) for g in month}), 1)

    def test_expectations_and_restored_opponents(self):
        with gzip.open(DATA / "top20_games.csv.gz", "rt", encoding="ascii") as f:
            for g in csv.DictReader(f):
                own = int(g["rating"])
                used, original = (
                    int(g["opponent_rating_used"]),
                    int(g["opponent_rating"]),
                )
                self.assertEqual(int(g["expected_pct"]), expected_percent(own - used))
                self.assertIn(g["color"], ("white", "black"))
                self.assertIn(float(g["score"]), (0, 0.5, 1))
                self.assertGreater(int(g["k"]), 0)
                self.assertLess(g["event_start"], g["period"])
                if g["archive_id"]:
                    self.assertEqual(abs(own - used), 400)
                    self.assertGreaterEqual(abs(own - original), 400)
                else:
                    self.assertEqual(used, original)

    def test_normal_replay_and_published_line(self):
        normal = list(
            monthly(self.roster, self.sample, self.lists, REPLAY_START, LAST, 1)
        )
        self.assertEqual([r["gap"] for r in normal], [0] * len(normal))
        for pid, history in groupby(self.history, key=lambda r: r["fide_id"]):
            prior, *following = history
            self.assertEqual(prior["gap"], 0)
            for row in following:
                self.assertEqual(row["published"], self.lists[pid][row["period"]])
                self.assertEqual(row["gap"], row["simulated"] - row["published"])
                if row["wins"] == row["losses"] == 0:
                    self.assertEqual(row["simulated"], prior["simulated"])
                if row["wins"] + row["draws"] + row["losses"] == 0:
                    self.assertEqual(row["published"], prior["published"])
                prior = row

    def test_each_tournament_against_its_own_report(self):
        for pid, games in self.sample.items():
            for _, group in groupby(games, key=lambda g: (g.period, g.event)):
                event = list(group)
                first = event[0]
                if first.start >= FIRST:
                    self.assertEqual(
                        first.opening_rating, as_of(self.lists[pid], first.start)
                    )
                for game in event:
                    self.assertEqual(game.opening_rating, first.opening_rating)
                    self.assertEqual(game.start, first.start)
                    if game.peer and game.start >= FIRST:
                        self.assertEqual(
                            game.opponent_rating,
                            as_of(self.lists[game.peer], game.start),
                        )
                reported = sum((int(g.score * 100) - g.expected) * g.k for g in event)
                self.assertEqual(
                    event_change(event, first.opening_rating, 1),
                    Decimal(reported) / 100,
                    (pid, first.period, first.event),
                )

    def test_carlsen_matches_independent_import(self):
        def key(g):
            return g.period, g.event, g.start, g.opponent_rating, g.score, g.k

        self.assertEqual(
            Counter(key(g) for g in self.sample[1503014]),
            Counter(key(g) for g in load_sample() if g.period > REPLAY_START),
        )
        start = "2026-05-01"
        reset = list(monthly(self.roster, self.sample, self.lists, start, LAST))
        final = {r["fide_id"]: r["simulated"] for r in reset if r["period"] == LAST}
        self.assertEqual(final[1503014], 2825)
        self.assertEqual(final[2020009], 2819)
        self.assertEqual(final[2016192], 2792)
        self.assertEqual(sum(r["draws"] for r in reset if r["fide_id"] == 1503014), 14)

    def test_historical_k_and_event_before_restart(self):
        game = Game(
            "2020-03-01", "one", "2020-01-27", 2200, 1, k=40, opening_rating=2200
        )
        self.assertEqual(event_change([game], 2200, 1), Decimal(20))
        path = replay([game], 0, "2020-02-01", initial_rating=2230)
        self.assertEqual(as_of(path, "2020-03-01"), 2250)

    def test_explain_gap(self):
        for weight, expected in ((0, 159), (0.5, 44), (1, 0)):
            summary = list(
                effects(self.roster, self.sample, self.lists, FIRST, LAST, weight)
            )
            self.assertEqual(summary[0]["gap"], expected)
            if weight == 0:
                self.assertEqual(summary[0]["draw_effect"], Decimal("392.1"))
                self.assertEqual(summary[0]["recalculation"], Decimal("-235.1"))
                self.assertEqual(summary[0]["rounding"], 2)
            for row in summary:
                terms = [row[k] for k in ("draw_effect", "recalculation", "rounding")]
                self.assertEqual(sum(terms), row["gap"])
                if weight == 1:
                    self.assertEqual(terms, [0, 0, 0])

    def test_replay_from_individual_reports_only(self):
        self.assertEqual(
            FIDE_START,
            max(g.period for gs in self.sample.values() for g in gs if g.twic_game),
        )
        direct = {
            pid: [g for g in games if not g.twic_game and g.period > FIDE_START]
            for pid, games in self.sample.items()
        }
        self.assertEqual(sum(map(len, direct.values())), 6265)
        self.assertEqual(sum(bool(g.peer) for gs in direct.values() for g in gs), 1796)
        inputs = (self.roster, direct, self.lists, FIDE_START, LAST)
        normal = list(monthly(*inputs, 1))
        self.assertEqual([r["gap"] for r in normal], [0] * 1320)
        self.assertEqual(sum(r["game_source"] == "FIDE" for r in normal), 654)
        checked = [{k: str(v) for k, v in r.items()} for r in monthly(*inputs)]
        self.assertEqual(checked, list(rows("top20_fide_history.csv")))
        data = build_data(FIDE_START, LAST, allow_restarts=False)
        self.assertFalse(any(p["supplemented"] for p in data["players"]))
        for filename, svg in (("fide", preview(data)), ("fide-gap", gap_chart(data))):
            ElementTree.fromstring(svg)
            self.assertEqual(
                (ROOT / "figures" / (filename + ".svg")).read_text(encoding="utf-8"),
                svg,
            )
        doc = (ROOT / "FIDE.md").read_text(encoding="utf-8")
        for i, p in enumerate(self.roster):
            half = data["runs"]["0"]["50"][i][-1]
            simulated = data["runs"]["0"]["0"][i][-1]
            self.assertIn(
                f"| [{p.display}](https://ratings.fide.com/profile/{p.fide_id}/chart) | "
                f"{len(direct[p.fide_id])} | {self.lists[p.fide_id][FIDE_START]:,} | "
                f"{p.published:,} | {half:,} | {simulated:,} | {simulated - p.published:+d} |",
                doc,
            )

    def test_monthly_csv_and_tracker_agree(self):
        self.assertEqual(
            list(rows("top20_history.csv")),
            [{k: str(v) for k, v in r.items()} for r in self.history],
        )
        data = build_data()
        packed = prefixes(data["runs"])
        for start, weights in packed.items():
            if start == "0":
                continue
            for weight, series in weights.items():
                for i, head in enumerate(series):
                    previous = data["runs"][str(int(start) - 1)][weight][i]
                    self.assertEqual(
                        head + previous[len(head) + 1 :],
                        data["runs"][start][weight][i],
                    )
        page = (ROOT / "tracker.html").read_text(encoding="utf-8")
        self.assertEqual(embed(page, data), page)
        gap = gap_chart(data)
        ElementTree.fromstring(gap)
        self.assertEqual(
            gap, (ROOT / "figures" / "top20-gap.svg").read_text(encoding="utf-8")
        )
        grid = preview(data)
        ElementTree.fromstring(grid)
        self.assertEqual(
            grid, (ROOT / "figures" / "top20.svg").read_text(encoding="utf-8")
        )
        for i, p in enumerate(data["players"]):
            records = [r for r in self.history if r["fide_id"] == p["id"]]
            self.assertEqual(
                data["runs"]["0"]["0"][i], [r["simulated"] for r in records]
            )
            self.assertEqual(p["published"], [r["published"] for r in records])
            self.assertEqual(
                p["record"], [[r["wins"], r["draws"], r["losses"]] for r in records]
            )
            self.assertEqual(
                p["expected"], [float(r["expected_points"]) for r in records]
            )
            self.assertAlmostEqual(
                sum(p["expected"]),
                sum(g.expected for g in self.sample[p["id"]]) / 100,
            )
            self.assertEqual(
                sum(float(r["points"]) for r in records),
                sum(g.score for g in self.sample[p["id"]]),
            )
            for j, weights in data["runs"].items():
                for run in weights.values():
                    self.assertEqual(run[i][0], p["published"][int(j)])
                    self.assertEqual(len(run[i]), len(records) - int(j))


if __name__ == "__main__":
    unittest.main()
