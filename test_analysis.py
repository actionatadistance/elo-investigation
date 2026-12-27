"""Offline checks for the scoring math and the published sample."""

import unittest
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

from analyze import Summary, load_games, summarize
from fetch_fide import fetch, parse_period


class ScoringTests(unittest.TestCase):
    def test_draws_preserve_half_a_point_each(self):
        games = [
            {"score": score, "expected": "0.6"}
            for score in ["1"] * 8 + ["0.5"] * 30 + ["0"] * 2
        ]
        result = summarize(games)
        self.assertEqual(result.points, 23)
        self.assertEqual(result.expected, 24)
        self.assertEqual(result.decisive_win_rate, 0.8)
        self.assertEqual(result.score_ceiling, 0.625)

    def test_no_draws(self):
        result = summarize([{"score": s, "expected": "0.5"} for s in ("1", "0", "1")])
        self.assertEqual(result.score_ceiling, 1)
        self.assertEqual(result.decisive_win_rate, 2 / 3)

    def test_invalid_data(self):
        with self.assertRaises(ValueError):
            summarize([])
        for score, expected in [("0.25", "0.5"), ("1", "1.2")]:
            with self.assertRaises(ValueError):
                summarize([{"score": score, "expected": expected}])


class SampleTests(unittest.TestCase):
    def test_coverage(self):
        games = load_games()
        self.assertEqual(len({g["event_id"] for g in games}), 58)
        self.assertEqual(len({g["period"] for g in games}), 52)
        self.assertEqual(summarize(games), Summary(186, 273, 25, Decimal("323.16")))

    def test_elite_opponents(self):
        games = [g for g in load_games() if int(g["opponent_rating_used"]) >= 2700]
        self.assertEqual(summarize(games), Summary(93, 225, 19, Decimal("205.73")))
        self.assertEqual(sum(g["color"] == "white" for g in games), 169)
        self.assertFalse(any(int(g["capped"]) for g in games))

    def test_filter_on_rating_advantage_and_event_years(self):
        earlier = load_games(2016, 2023, 2600, (75, 124))
        recent = load_games(2024, 2026, 2600, (75, 124))
        self.assertEqual(summarize(earlier), Summary(47, 89, 8, Decimal("91.36")))
        self.assertEqual(summarize(recent), Summary(5, 16, 6, Decimal("16.92")))
        self.assertEqual(sum(g["color"] == "white" for g in earlier), 72)
        self.assertTrue(all(g["capped"] == "0" for g in load_games(gap=(400, 400))))
        self.assertEqual(len(load_games(gap=(600, 900))), 2)

    def test_classical_world_championship_2018(self):
        match = summarize(g for g in load_games() if g["event_id"] == "205801")
        self.assertEqual(match, Summary(0, 12, 0, Decimal("6.00")))
        self.assertIsNone(match.decisive_win_rate)
        self.assertEqual(match.score_ceiling, 0.5)


class SourceTests(unittest.TestCase):
    def test_offline_and_rate_limited_imports_stop_cleanly(self):
        with (
            TemporaryDirectory() as directory,
            patch("fetch_fide.DATA", Path(directory)),
            patch("fetch_fide.time.sleep"),
            patch("fetch_fide.urlopen") as request,
        ):
            blank = Path(directory) / "raw" / "empty.html"
            blank.parent.mkdir()
            blank.write_text("\ufeff\n", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                fetch("empty.html", "/report", "/profile", allow_network=False)
            request.assert_not_called()
            request.side_effect = HTTPError(
                "/report", 429, "Too many requests", {"Retry-After": "7200"}, None
            )
            with self.assertRaisesRegex(RuntimeError, "Retry-After 7200"):
                fetch("empty.html", "/report", "/profile")
            request.assert_called_once()
            self.assertEqual(blank.read_text(encoding="utf-8"), "\ufeff\n")

    def test_empty_response_retried_and_valid_response_cached(self):
        with (
            TemporaryDirectory() as directory,
            patch("fetch_fide.DATA", Path(directory)),
            patch("fetch_fide.time.sleep"),
            patch("fetch_fide.sys.stderr", StringIO()),
            patch("fetch_fide.urlopen") as request,
        ):
            request.side_effect = [
                BytesIO(b"\xef\xbb\xbf"),
                BytesIO(b"Standard Ratings February 2019"),
            ]
            for _ in range(2):
                result = fetch("test.html", "/report", "/profile")
                self.assertEqual(result, "Standard Ratings February 2019")
            self.assertEqual(request.call_count, 2)

    def test_report(self):
        # A synthetic row where the favorite drew, losing 0.8 rating points at K=10.
        page = """
        Standard Ratings February 2019 <a href=/report.phtml?event=123&t=0>Sample</a>
        <span class="dates_span">2019-01-01</span><span class="dates_span">2019-01-02</span>
        <table><tr><td>Header</td></tr>
        <tr><td>2780</td><td>2835</td><td></td><td></td><td></td>
        <td>0.50</td><td>1</td><td>-0.08</td><td>10</td><td>-0.80</td></tr>
        <tr><td><span class="black_note">&nbsp;</span>Opponent</td>
        <td>g</td><td></td><td>2780</td><td></td>
        <td>0.50</td><td>1</td><td>-0.08</td><td>10</td><td>-0.80</td></tr></table>"""
        (game,) = parse_period("2019-02-01", page, 1)
        self.assertEqual(game["expected"], Decimal("0.58"))
        self.assertEqual(game["color"], "black")
        with_note = page.replace(
            "<table>", "<table><tr><td>NOTE: K factor changed</td></tr>"
        ).replace("<td>10</td><td>-0.80</td>", "<td>20</td><td>-1.60</td>")
        (adjusted,) = parse_period("2019-02-01", with_note, 1, include_k=True)
        self.assertEqual(adjusted["k"], 20)
        with self.assertRaisesRegex(ValueError, "K factor"):
            parse_period(
                "2019-02-01", with_note.replace("-1.60", "-0.80"), 1, include_k=True
            )
        with self.assertRaisesRegex(ValueError, "missing"):
            parse_period("2019-03-01", page, 1)
        with self.assertRaisesRegex(ValueError, "chart"):
            parse_period("2019-02-01", page, 2)
        with self.assertRaisesRegex(ValueError, "totals"):
            parse_period("2019-02-01", page.replace("-0.08", "-0.09", 1), 1)


if __name__ == "__main__":
    unittest.main()
