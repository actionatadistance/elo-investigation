"""Check local player linkage, rating updates, frozen comparisons and holdouts."""

import csv
import unittest
from collections import Counter
from unittest.mock import patch

from compare import Game
from counterfactual import DATA, event_expectations, expected_percent, rows
from extract_replays import checked, online
from sample_checks import check, comparisons, features, result_losses, segments
from sample_replay import (
    Match,
    Player,
    Ratings,
    evaluate,
    fit,
    load,
    one_player,
    paired,
    player_rows,
    replay,
    schedules,
)
from sample_shifts import shifts
from top20 import LAST, events_for, period_games, results


def game(opponent, score, *, opening=2400, month="2025-01", broadcast=1, k=10):
    return Match(Game(month, broadcast, opening, opponent, score), month, 1, 2, k, k)


class Replays(unittest.TestCase):
    def test_freeze_then_score_including_the_omitted_draw(self):
        games = [game(2200, 0.5), game(2400, 1)]
        schedule = schedules(games)[1]
        path = replay(schedule, 2410)
        self.assertEqual(path.final, Ratings(2410, 2402, 2405))
        self.assertEqual(path.opening["2025-01"], Ratings(2400, 2400, 2400))
        scored = list(one_player(schedule, path.final))
        self.assertEqual(len(scored), 2)
        for side, estimates in scored:
            self.assertEqual(
                estimates,
                tuple(
                    expected_percent(r - side.opponent_rating)
                    for r in (2400, 2410, 2402, 2405)
                ),
            )

    def test_period_order_and_no_reset_to_new_published_rating(self):
        games = [game(2400, 0, opening=2500, month="2025-02"), game(2400, 1)]
        path = replay(schedules(games)[1], 2490)
        self.assertEqual(path.first, 2400)
        self.assertEqual(path.opening["2025-02"], Ratings(2500, 2405, 2405))
        self.assertEqual(path.final, Ratings(2490, 2400, 2400))

    def test_k_limit_is_the_same_for_both_updates(self):
        games = [game(2400, score, k=40) for score in (1, 0.5)] * 10
        self.assertEqual(
            replay(schedules(games)[1], 2400).final, Ratings(2400, 2575, 2575)
        )

    def test_largest_cap_changes_only_in_replay(self):
        games = [
            game(r, s, opening=2600, month="2024-01")
            for r, s in [(2000, 0.5), (2150, 1)]
        ]
        schedule = schedules(games)[1]
        path = replay(schedule, 2600)
        self.assertEqual(path.final.ignoring, 2601)
        first, second = list(one_player(schedule, path.final))
        self.assertEqual(first[1][-1], expected_percent(400))
        self.assertEqual(second[1][-1], expected_percent(451))

    def test_online_rounds_negative_halves_away_from_zero(self):
        m = game(2210, 0.5, broadcast=0)._replace(period="000005")
        self.assertEqual(
            replay(schedules([m])[1], 2380).final, Ratings(2380, 2397, 2400)
        )

    def test_one_or_both_endpoints_and_missing_published(self):
        games = [game(2200, 0.5)]
        players = {1: Player(2390, None, None), 2: Player(2230, None, None)}
        table = {(r[1], r[3]): r for r in evaluate("broadcasts", players, games)}
        self.assertEqual(table["one", "all"][4], 2)
        self.assertEqual(table["both", "all"][4], 1)
        self.assertEqual(table["one", "draw"][9], 2)
        self.assertEqual(
            paired(games[0], Ratings(2390, 2397, 2400), Ratings(2230, 2203, 2200)),
            tuple(map(expected_percent, (200, 160, 194, 200))),
        )
        players[2] = Player(None, None, None)
        table = {(r[1], r[3]): r for r in evaluate("broadcasts", players, games)}
        self.assertEqual(table["one", "all"][4], 1)
        self.assertNotIn(("both", "all"), table)

    def test_train_and_test_are_disjoint_and_preserve_duplicates(self):
        before = game(2300, 1, broadcast=1)
        later = game(2350, 0, month="2026-02", broadcast=2)
        reused = game(2350, 1, month="2026-02", broadcast=1)
        wide = game(1999, 0.5, month="2026-02", broadcast=3)
        stale = later._replace(period="2025-12")
        train, test = segments([before, later, reused, later, wide, stale])
        self.assertEqual(train, [before])
        self.assertEqual(test, [later, later])
        players = {1: Player(2510, 2410, 20), 2: Player(2390, 2310, 20)}
        paths, _ = fit(train, players, january=True)
        self.assertEqual(paths[1].final, Ratings(2410, 2404, 2404))
        pairs = list(comparisons(test, paths, True))
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs[0][3][0], expected_percent(100))
        self.assertEqual(pairs[0][3], pairs[1][3])

    def test_draw_curves_use_each_scales_gap_and_lower_level(self):
        xs = features(Ratings(2780, 2790, 2900), Ratings(2590, 2600, 1988))
        self.assertEqual(xs, [(2500, 1.9), (2600, 1.9), (2000, 9.12)])

    def test_compare_replays_without_any_published_endpoints(self):
        players = {p: Player(None, None, None) for p in (1, 2)}
        (row,) = shifts("broadcasts", players, [game(2200, 0.5)])
        self.assertEqual(row[:9], ["broadcasts", "all", 2, 1, 0, 2, 1, 1, 1])
        self.assertEqual(row[9:11], ["194.000", "200.000"])
        self.assertAlmostEqual(float(row[11]), (expected_percent(194) / 100 - 0.5) ** 2)

    def test_later_outcomes_reuse_point_errors_and_split_tied_picks(self):
        key = (11, (1, 2))
        forecasts = (64, 50, 42)
        drawn = dict(result_losses(key, forecasts, 0.5))
        self.assertEqual(set(drawn), {"points_mse", "drawn_points_mse"})
        self.assertIs(drawn["points_mse"], drawn["drawn_points_mse"])
        self.assertAlmostEqual(drawn["points_mse"].published, 0.14**2)
        for score, expected in ((1, (0, 0.5, 1)), (0, (1, 0.5, 0))):
            decision = dict(result_losses(key, forecasts, score))
            self.assertNotIn("drawn_points_mse", decision)
            self.assertIs(decision["points_mse"], decision["decisive_points_mse"])
            self.assertEqual(decision["decisive_winner_error"][2:], expected)

    def test_draw_models_score_a_draw_as_one_and_leave_inference_blank(self):
        games = [game(2200, 0.5)]
        players = {p: Player(2400, None, None) for p in (1, 2)}
        paths, _ = fit(games, players)
        models = [
            {None: lambda x: 0.6, 2400: lambda x: 0.8, 2200: lambda x: 0.7}
            for _ in range(3)
        ]
        raw, levels = list(check(games, paths, True, models, later=False))
        self.assertEqual(raw[3:6], ["draw_brier", 1, 1])
        self.assertEqual(list(map(float, raw[6:9])), [0.16, 0.16, 0.16])
        self.assertEqual(list(map(float, levels[6:9])), [0.04, 0.09, 0.09])
        self.assertEqual(levels[9:], [""] * 10)


class Linkage(unittest.TestCase):
    def test_positional_join_rejects_a_different_game_or_length(self):
        g = Game("2024-02", 1, 2400, 2300, 1)
        raw = [(("2024-02", b"Event", 2400, 2300, 0), (1, 2), "2024-02")]
        with patch("extract_replays.sample", return_value=[g]):
            with self.assertRaises(ValueError):
                list(checked("broadcasts", raw))
            with self.assertRaises(ValueError):
                list(checked("broadcasts", []))

    def test_online_no_names_and_no_filling_a_missing_last_change(self):
        g = Game("2026-11", 0, 1500, 1490, 1)
        row = (g.month, None, g.white, g.black, g.score)
        last = {
            b"White": b"A",
            b"Black": b"B",
            b"UTCDate": b"2026.11.01",
            b"UTCTime": b"01:23:00",
            b"BlackRatingDiff": b"-7",
        }
        first = last | {
            b"White": b"a",
            b"WhiteRatingDiff": b"+12",
            b"UTCTime": b"01:00:00",
        }
        with (
            patch(
                "extract_replays.online_games", return_value=[(row, last), (row, first)]
            ),
            patch("extract_replays.sample", return_value=[g, g]),
        ):
            links, players = online([])
        self.assertEqual(links, [("000002", 1, 2, 10, 10), ("000001", 1, 2, 10, 10)])
        self.assertEqual(
            players, [(1, None, None, None, None), (2, 1483, None, None, None)]
        )


class Snapshots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.players, cls.games = load("broadcasts")

    def test_counts_and_full_holdout(self):
        self.assertEqual((len(self.games), len(self.players)), (197442, 18089))
        self.assertEqual(sum(p.final is not None for p in self.players.values()), 18078)
        self.assertEqual(sum(p.listed for p in self.players.values()), 2059677)
        train, test = segments(self.games)
        self.assertEqual((len(train), len(test)), (119863, 72007))
        earlier = {
            p for m in train for p in (m.white, m.black) if self.players[p].january
        }
        self.assertEqual(
            sum(m.white in earlier and m.black in earlier for m in test), 57189
        )

    def test_original_roster(self):
        with (DATA / "broadcasts_top20.csv").open(encoding="utf8", newline="") as f:
            expected = list(csv.reader(f))
        self.assertEqual(
            [
                [str(x) for x in row]
                for row in player_rows(self.players, self.games, roster_only=True)
            ],
            expected,
        )
        comparison = list(rows("broadcasts_top20.csv"))
        self.assertEqual(sum(int(r["games"]) for r in comparison), 2407)
        self.assertEqual(
            [
                r["player"]
                for r in comparison
                if float(r["ignoring_mse"]) < float(r["published_mse"])
            ],
            ["Magnus Carlsen"],
        )

    def test_carlsen_broadcast_coverage_against_fide(self):
        p = next(p for p, v in self.players.items() if v.rank == 1)
        observed = schedules(m for m in self.games if p in (m.white, m.black))[p]
        keys = Counter(
            (
                g.rating,
                g.opponent_rating,
                "white" if g.match.white == p else "black",
                g.score,
            )
            for g in observed
        )
        official = period_games(results(), "2024-01-01", LAST)[1503014]

        def key(g):
            return (g.opening_rating, g.opponent_rating, g.color, g.score)

        available = Counter(map(key, official))
        self.assertTrue(all(available[k] == n == 1 for k, n in keys.items()))
        for rating, expected in [(2804, (26.13, 12.72)), (2842, (28.14, 13.69))]:
            totals = Counter()
            for event in events_for(official):
                for g, estimate in zip(
                    event, event_expectations(event, rating), strict=True
                ):
                    totals[key(g) in keys] += estimate
            self.assertEqual((totals[True] / 100, totals[False] / 100), expected)

    def test_online_csv(self):
        players, games = load("online")
        self.assertEqual((len(players), len(games)), (10605, 13265))
        generated = [[str(v) for v in r] for r in evaluate("online", players, games)]
        self.assertEqual(
            generated,
            [
                list(r.values())
                for r in rows("sample_ratings.csv")
                if r["source"] == "online"
            ],
        )
