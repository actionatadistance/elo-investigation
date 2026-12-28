# Does published Elo predict scores better than the no-draw replay?

**For these games, yes.** When both sides used published ratings, mean
squared error was **2.67% lower** than when both used simulated ratings.
The two-sided test grouped by FIDE event gives **p = 0.00058**. Evidence
for generalizing to a different group of players is weaker.

[Game-level errors](data/paired_forecasts.csv) · [Calculation](paired_forecasts.py) · [Rating histories](FIDE.md)

## Compare the same 898 games

We used the [July 2021 replay](FIDE.md) through the December 2026 list.
All 898 games are from individual FIDE reports. Both players belong to
the December 2026 Open top 20. Count each game once, including repeated
meetings. The [broader test](RATINGS.md#which-rating-predicted-later-results-better)
that favored published Elo for 19 of 20 players kept the opponent's
published rating fixed.

| Ratings used to predict the game | Mean squared error | Excess over published |
|:--|--:|--:|
| Published vs published | **0.085117** | — |
| Simulated vs simulated | 0.087455 | 0.002338 |
| Simulated vs published, averaging the two sides' errors | 0.089693 | 0.004576 |

Using simulated ratings on both sides closes **48.9%** of the gap between
the mixed comparison and published ratings. That reduction in error is
0.002238 (95% interval 0.001308 to 0.003168, event-grouped p = 0.0000054).

The simulated ratings are the two independent histories in the tracker.
Each player's rating updates use all their games and historical opponent
ratings. A draw contributes zero to those updates. At prediction time,
we use both simulated ratings as of the tournament's opening. This
experiment leaves the rest of the rating pool unchanged.

For each rating gap, use [FIDE table 8.1.2](https://handbook.fide.com/chapter/B022024)
to predict White's expected points. Subtract White's actual score
(1, ½ or 0) and square the result. For the mixed case, simulate White
alone, then Black alone, and average the two squared errors. That gives
both colors equal weight. All the relevant rating gaps are within 400.

## Where the difference comes from

| Games | Count | Published error | Simulated error | Difference | Two-sided p by event |
|:--|--:|--:|--:|--:|--:|
| All | 898 | 0.085117 | 0.087455 | +0.002338 | 0.00058 |
| Drawn | 592 | 0.004679 | 0.007580 | +0.002901 | < 0.000001 |
| Decisive | 306 | 0.240736 | 0.241986 | +0.001250 | 0.512 |

Draws account for **81.8%** of the total observed error reduction.
On a drawn game, whichever forecast is closer to ½ will score better.
On decisive games the 95% interval for the difference spans −0.00252 to
+0.00502. These last two rows separate games by the outcome *after*
play. Neither model knew in advance whether a game would be decisive.
Carlsen or Caruana played in 168 of those 592 draws. Their games
accounted for [66.2% of the saving on draws](DRAW_BREAKDOWN.md#two-other-comparisons).
For a separate test of how well the ratings predict **which games end
in draws**, see [the draw forecasts](DRAWS.md#what-about-the-top-20).

## How sensitive is the inference?

For each game take simulated squared error minus published squared error.
A positive difference favors published Elo. The null hypothesis is that
the **expected difference is zero**. These are two-sided, exploratory
tests on historical forecasts, with no adjustment for multiple comparisons.

| How uncertainty is estimated | Groups | 95% interval for mean difference | p |
|:--|--:|--:|--:|
| Cluster by FIDE event ID | 120 | +0.00103 to +0.00365 | 0.00058 |
| Cluster by unordered pair of players | 153 | +0.00067 to +0.00401 | 0.00642 |
| Leave one player out at a time | 20 | −0.00035 to +0.00502 | 0.084 |

The first two rows use the same game-weighted estimate. The first allows
dependence within an event, the second within a repeated matchup. Each
assumes independence across its groups. A player can appear in many
events and against many opponents. Some competitions also have multiple
FIDE event IDs.

For the [clustered standard error](https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2014_July_09.pdf),
center each game difference on the overall mean, then sum within each
group. With G groups and N games, the variance estimate is the sum of
the squared group totals times G / ((G − 1) × N²). Use a Student t
reference with G − 1 degrees of freedom.

The third row is an illustrative [leave-one-player-out jackknife](https://proceedings.mlr.press/v119/lin20c/lin20c.pdf).
Remove each player's games from evaluation in turn, holding the forecasts
fixed. All 20 remaining-sample means favor published ratings, ranging
from +0.00188 to +0.00296. For a sensitivity check, use the ordinary
jackknife variance, 19/20 times the sum of squared deviations of those
20 means from their average, and a t reference with 19 degrees of
freedom. We selected these players using the final list. They are a
small, nonrandom group, so this last p-value is only a rough guide to
roster sensitivity.

## What about 18 of 20 players?

Published ratings had lower average error for 18 players. The two
exceptions were Wesley So and Alireza Firouzja. Each game contributes
to both participants' averages, so treating the 20 outcomes as independent
coin tosses would count shared evidence twice.

As a separate [randomization check](https://ivancanay.com/papers/randomization-tests-symmetry-2017.pdf),
swap the published and simulated forecast labels with probability ½
independently for each FIDE event, keeping all its games together.
Recompute how many players favor each method. This assumes the joint
error differences are symmetric under these event-level swaps, a stronger
assumption than equality of the overall mean.

In one million randomizations, 2,365 put at least 18 players on the same
side in either direction. With the plus-one correction, **p ≈ 0.00237**.
The same swaps yielded p ≈ 0.00174 for the absolute mean error difference.
These checks assess prediction accuracy within this sample. They cannot
establish a unique measure of chess strength or tell us how players
would respond to different incentives.

## Reproduce offline

Use Python 3.10 or newer. The randomization uses seed 1729. The CSV
contains both ratings before each event, the result from White's side
and the three squared errors per game.

```sh
python3 paired_forecasts.py
python3 paired_forecasts.py --flips 1000000
python3 paired_forecasts.py --games > data/paired_forecasts.csv
python3 -m unittest -q
```
