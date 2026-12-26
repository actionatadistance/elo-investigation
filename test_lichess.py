"""Small offline fixtures for PGN filtering and rating-list joins."""

import csv
import gzip
import hashlib
import io
import unittest
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from counterfactual import rows
from extract_lichess import (
    broadcast_games,
    date_key,
    games,
    long_clocks,
    matched_month,
    months,
    online_classical,
    online_games,
    signature,
    source_url,
    verify,
    write_sample,
)

MOVES = b"1. e4 { [%clk 1:30:02] } 1... e5 { [%clk 1:29:59] } 2. Nf3 1-0"


class PgnTests(unittest.TestCase):
    def test_duplicate_tags_and_unplayed_games(self):
        raw = (
            b'[Event "a"]\n[Event "a"]\n[Result "1-0"]\n\n'
            + MOVES
            + b'\n\n[Event "b"]\n[Result "*"]\n'
        )
        first, second = games(io.BytesIO(raw))
        self.assertEqual(first, (1, {b"Event": b"a", b"Result": b"1-0"}, MOVES))
        self.assertEqual(second, (2, {b"Event": b"b", b"Result": b"*"}, b""))

    def test_limit_counts_all_games_and_requires_complete_records(self):
        raw = b'[Event "Rated Blitz game"]\n[Result "0-1"]\n[Event "Rated Classical game"]\n[Result "1-0"]\n[Event "Rated Classical game"]\n'
        selected = list(games(io.BytesIO(raw), online=True, limit=2))
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0][0], 2)
        with self.assertRaises(ValueError):
            list(games(io.BytesIO(raw), online=True, limit=3))

    def test_opening_clocks(self):
        self.assertTrue(long_clocks(MOVES))
        self.assertFalse(long_clocks(MOVES.replace(b"1:30:02", b"0:03:02")))
        self.assertFalse(
            long_clocks(MOVES.replace(b"[%clk 1:29:59]", b"") + b" { [%clk 1:29:55] }")
        )
        self.assertFalse(long_clocks(b"1. e4 1... e5 0-1"))
        self.assertEqual(
            signature(MOVES), signature(b"1.e4! { annotated } e5 2.Nf3 1-0")
        )
        self.assertNotEqual(signature(MOVES), signature(MOVES.replace(b"Nf3", b"Nc3")))

    def test_date_and_pair_must_match_one_list(self):
        played = date_key({b"UTCDate": b"????.??.??", b"Date": b"2025.01.01"})
        self.assertEqual(played, date(2025, 1, 1))
        allowed = months(played)
        self.assertEqual(allowed, ("2025-01", "2024-12"))
        ratings = {"2025-01": {1: 2750, 2: 2651}, "2024-12": {1: 2749, 2: 2650}}
        self.assertIsNone(matched_month(played, ratings, (1, 2), (2750, 2650), allowed))
        self.assertEqual(
            matched_month(played, ratings, (1, 2), (2749, 2650), allowed), "2024-12"
        )
        self.assertIsNone(
            matched_month(played, ratings, (1, 2), (2749, 2650), ("2025-01",))
        )

    def test_broadcast_excludes_variants_duplicates_and_short_tiebreaks(self):
        tags = {
            b"BroadcastName": b"Open",
            b"Result": b"1-0",
            b"Variant": b"Standard",
            b"Date": b"2025.01.01",
            b"WhiteElo": b"2600",
            b"BlackElo": b"2700",
            b"WhiteFideId": b"1",
            b"BlackFideId": b"2",
            b"TimeControl": b"90+30",
        }
        records = [
            {"source": "broadcasts", "month": "2025-01"},
            {"source": "fide", "month": "2025-01", "file": "test.zip"},
        ]
        example = [
            (tags, MOVES),
            (tags, MOVES.replace(b"1:30:02", b"1:30:03")),
            (tags, MOVES.replace(b"1:30:02", b"0:03:00")),
            (tags | {b"Variant": b"Chess960"}, MOVES),
            (tags | {b"Date": b"2024.09.01"}, MOVES),
        ]
        counts = Counter()
        with (
            patch("extract_lichess.fide_ratings", return_value={1: 2600, 2: 2700}),
            patch("extract_lichess.archive_games", return_value=example),
        ):
            self.assertEqual(
                list(broadcast_games(records, counts)),
                [("2025-01", b"Open", 2600, 2700, 1)],
            )
        self.assertEqual(
            [
                counts[key]
                for key in (
                    "raw",
                    "standard_result",
                    "long",
                    "in_range",
                    "verified",
                    "unique",
                )
            ],
            [5, 4, 3, 2, 2, 1],
        )

    def test_online_uses_platform_classification(self):
        tags = {
            b"TimeControl": b"900+15",
            b"Result": b"1/2-1/2",
            b"Termination": b"Insufficient material",
            b"WhiteElo": b"1801",
            b"BlackElo": b"1712",
        }
        self.assertTrue(online_classical(tags))
        self.assertFalse(online_classical(tags | {b"TimeControl": b"900+14"}))
        records = [{"source": "online", "month": "2026-11", "games": "5"}]
        example = [
            (tags, MOVES),
            (tags | {b"WhiteTitle": b"BOT"}, MOVES),
            (tags | {b"BlackElo": b"1700?"}, MOVES),
            (tags, b"1. e4 0-1"),
            (tags | {b"Termination": b"Abandoned"}, MOVES),
        ]
        with patch("extract_lichess.archive_games", return_value=example):
            self.assertEqual(
                list(online_games(records, Counter())),
                [("2026-11", None, 1801, 1712, 0.5)],
            )

    def test_sample_replaces_broadcast_name_with_group_number(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "games.csv.gz"
            write_sample(
                path,
                [
                    ("2024-01", b"A", 2600, 2700, 0),
                    ("2024-02", b"A", 2700, 2600, 1),
                    ("2024-02", b"B", 2600, 2600, 0.5),
                ],
            )
            with gzip.open(path, "rt") as f:
                self.assertEqual(
                    [r["broadcast"] for r in csv.DictReader(f)], ["1", "1", "2"]
                )
            record = {
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            verify(path, record)
            with self.assertRaises(ValueError):
                verify(path, record | {"sha256": "0" * 64})

    def test_source_manifest(self):
        files = list(rows("archives.csv"))
        self.assertEqual(
            Counter(r["source"] for r in files),
            {"broadcasts": 35, "fide": 36, "online": 1},
        )
        self.assertEqual(
            sum(int(r["games"]) for r in files if r["source"] == "broadcasts"), 973423
        )
        self.assertTrue(
            all(len(r["sha256"]) == 64 and int(r["bytes"]) > 0 for r in files)
        )
        online = next(r for r in files if r["source"] == "online")
        self.assertEqual(int(online["bytes"]), 768 * 1024**2)
        self.assertEqual(int(online["games"]), 2000000)

    def test_archive_urls(self):
        self.assertEqual(
            source_url({"source": "online", "file": "local.zst", "month": "2026-11"}),
            "https://database.lichess.org/standard/lichess_db_standard_rated_2026-11.pgn.zst",
        )


if __name__ == "__main__":
    unittest.main()
