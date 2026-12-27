"""Verify pre-event forecasts and the paired comparison of rating rules."""

import unittest
from dataclasses import replace

from counterfactual import expected_percent, rows
from evaluate_top20 import SPLIT, comparison, observations
from top20 import FIRST, LAST, Result, rating_lists, results


class ForecastCheck(unittest.TestCase):
    def test_no_current_event_information(self):
        # A July draw changes the August list. A late June report is not scored.
        first = Result(
            "2021-08-01",
            "a",
            SPLIT,
            2000,
            0.5,
            opening_rating=2100,
            expected=expected_percent(100),
        )
        late = replace(
            first, event="b", start="2021-06-30", opponent_rating=2100, expected=50
        )
        last = replace(
            first,
            period="2021-09-01",
            event="c",
            start="2021-08-03",
            opening_rating=2099,
            expected=expected_percent(99),
        )
        for score in (0, 0.5, 1):
            games = [first, late, replace(last, score=score)]
            a, b = observations({42: games}, {42: {SPLIT: 2100}}, SPLIT, last.period)
            self.assertEqual(a.game.event, "a")
            self.assertEqual(set(a.gaps.values()), {100})
            self.assertEqual(b.game.event, "c")
            self.assertEqual(b.gaps, {"published": 99, "half": 99, "ignore": 100})

    def test_common_sample_and_split(self):
        sample, lists = results(), rating_lists()
        training = list(observations(sample, lists, FIRST, SPLIT))
        test = list(observations(sample, lists, SPLIT, LAST))
        self.assertFalse(
            {r.game.event for r in training} & {r.game.event for r in test}
        )
        self.assertTrue(all(r.game.period <= SPLIT for r in training))
        self.assertTrue(
            all(r.game.start >= SPLIT and not r.game.twic_game for r in test)
        )
        self.assertEqual(len(test), 6030)
        self.assertEqual(sum(r.game.score != 0.5 for r in test), 2675)
        for r in training + test:
            self.assertLessEqual(max(map(abs, r.gaps.values())), 400)
            self.assertEqual(expected_percent(r.gaps["published"]), r.game.expected)

    def test_accuracy_export(self):
        groups = list(comparison())
        saved = list(rows("top20_accuracy.csv"))
        self.assertEqual(len(groups), 4)
        self.assertEqual(len(saved), 84)
        for overall, *group in groups:
            self.assertEqual(len(group), 20)
            self.assertEqual(sum(r["test"] for r in group), overall["test"])
            for r in (overall, *group):
                self.assertEqual(
                    saved.pop(0),
                    {
                        k: f"{v:.6f}" if isinstance(v, float) else str(v)
                        for k, v in r.items()
                    },
                )
        for group, better in zip(groups, (1, 18, 5, 19), strict=True):
            self.assertEqual(
                sum(r["table_ignore"] < r["table_published"] for r in group[1:]), better
            )


if __name__ == "__main__":
    unittest.main()
