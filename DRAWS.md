# Can Elo tell us whether a game will be drawn?

**The ratings help. FIDE's table alone leaves the draw probability open.**
For example, our model estimates a **37%** chance of a draw for 2100 vs
2000 and **55%** for 2700 vs 2600. FIDE gives both favorites the same
expected score of 0.64.

[Run the calculation](draws.py) · [Tournament sample](STUDY.md#tournament-selection) · [Top 20 games](data/paired_forecasts.csv)

## What a draw does to Elo

[FIDE §§8.1.2 and 8.3](https://handbook.fide.com/chapter/B022024) use the
rating difference to predict points. A win earns 1, a draw ½ and a loss 0.
With a 100-point lead and K = 10, a draw contributes
`10 × (0.50 − 0.64) = −1.4` rating points to the favorite's update. The
opponent gains 1.4 at the same K. FIDE rounds the total for the rating period.

Expected points equal **P(win) + ½ × P(draw)**. Two hypothetical sets
of outcomes illustrate why expected points alone cannot tell us how often
a draw will happen.

| Favorite wins | Draw | Favorite loses | Expected points |
|--:|--:|--:|--:|
| 54% | 20% | 26% | 0.64 |
| 34% | 60% | 6% | 0.64 |

In our [previous comparison](SIGNIFICANCE.md), a draw at that gap
gave the published forecast a squared error of `(0.64 − 0.50)² = 0.0196`.
The closer the forecast was to ½, the better it did on drawn games.
Even a perfect score on those games would tell us little about a
model's ability to identify draws in advance.

## Predicting the draw itself

Here the outcome is **1 for a draw and 0 for either player winning**.
We use the Brier score, the average of `(predicted probability − outcome)²`.
Lower is better. A 70% forecast incurs 0.09 error on a draw and 0.49
on a decisive game.

We fitted the models to **117,423** long tournament games from 2024–25.
Both players' ratings match a FIDE standard list. We tested them on
**72,007** games from January–November 2026 on [Lichess broadcasts](https://database.lichess.org/#broadcasts).
We kept gaps up to 400 and excluded test broadcast names seen in training.
These are the same [games and split](STUDY.md#which-model-predicts-later-games)
as in the point forecast study. The broadcasts use a clock filter, so some
games may fall outside FIDE's standard classification.

| Absolute published gap | Observed draws in 2026 | Draw rate |
|:--|--:|--:|
| 0–49 | 6,172 / 12,702 | 48.6% |
| 50–99 | 6,548 / 14,472 | 45.2% |
| 100–199 | 10,408 / 27,133 | 38.4% |
| 200–299 | 3,818 / 13,217 | 28.9% |
| 300–400 | 841 / 4,483 | 18.8% |

The gaps also differ in the mix of players. To account for playing level,
we fit a separate logistic curve in each band of the lower player's
rating. Each curve uses the absolute gap in hundreds of Elo points.
The table shows **fitted chances** for exact gaps. The draw model
pools both colors.

| Lower rating | Equal ratings | 50 apart | 100 apart |
|:--|--:|--:|--:|
| 2000–2199 | 44.5% | 40.7% | 37.0% |
| 2200–2399 | 50.8% | 46.6% | 42.4% |
| 2400–2499 | 62.0% | 56.3% | 50.4% |
| 2500–2599 | 66.7% | 60.9% | 54.9% |
| 2600+ | 68.3% | 61.9% | 55.1% |

There is also a [direct comparison](STUDY.md#holding-the-gap-and-color-constant)
over all years. Giving equal weight to each gap from 75 to 124 and
each color, the bottom and top bands drew **37.49%** and **56.38%** of
the time. The favorites scored almost identical shares of the points,
**60.40%** and **60.49%**. Stronger favorites both won and lost less often.

### How much did the ratings improve the forecast?

| Information used | Brier score in 2026 | Reduction from constant |
|:--|--:|--:|
| Constant training draw rate (39.39%) | 0.237044 | — |
| Lower player's rating band only | 0.230649 | 2.70% |
| Absolute gap only | 0.229804 | 3.05% |
| Rating band and gap | **0.226859** | **4.30%** |

The band-only model uses each band's historical draw rate. The gap-only
model fits a single logistic curve. Adding the gap to the band model
reduced mean error by **0.00379** (95% interval 0.00325 to 0.00433).
Adding the band to the gap model reduced it by **0.00295** (0.00243 to
0.00346). Both comparisons and the gap-only comparison with the constant
have p < 0.001. The improvements are modest even with strong evidence
that the ratings help.

## What about the top 20?

The [fixed December 2026 top 20](FIDE.md) drew 592 of their 898 games
against one another since July 2021. They drew **428/646 (66.3%)** with
a published gap under 50, **130/192 (67.7%)** at 50–99 and **34/60
(56.7%)** at 100 or more.

We fitted two new draw curves to the **672 games** reported by the
January 2026 rating list. Each used its own scale of pre-event gaps.
The simulated ratings ignore draws in each player's rating updates.
Both curves learn from *every* outcome, including draws. We tested them
on **226 games** that began in 2026, including 139 draws.

| Top 20 forecast | Brier score in 2026 | Two-sided p vs constant |
|:--|--:|--:|
| Constant training draw rate (67.41%) | **0.240253** | — |
| Published vs published gap | 0.241244 | 0.635 |
| Simulated vs simulated gap | 0.242428 | 0.223 |

Neither curve beat the constant in this test. Published gaps did a little
better than simulated gaps. The difference in their favor was **0.00118**
(95% interval −0.00067 to +0.00304, **p = 0.199**). Only **five** test
games had a published gap of 100 or more. These games give us little
precision about how the chance of a draw changes over a wide range of gaps.
The [earlier p = 0.00058](SIGNIFICANCE.md) measured which set of ratings
predicted **points** better in all 898 games. It used a different target
and more games.

The [breakdown by game, player and year](DRAW_BREAKDOWN.md) locates the
small 2026 advantage in 46 games where the simulation narrowed an already
small gap. Both models estimated too many draws in that group.
The [final rating test](FINAL_ELO.md#what-about-predicting-a-draw-itself)
keeps the curves fixed and substitutes each player's December Elo on every game.

## Reproduce and interpret the tests

Run `python3 draws.py` with Python 3.10 or newer. It uses the bundled
data and standard library. Each [paired test](paired_forecasts.py)
compares the two squared errors on each game and tests for zero mean
difference. The 95% intervals and two-sided p-values use a Student t
reference with one fewer degree of freedom than the number of groups.
We group by broadcast name (1,383) or FIDE event ID (25).

These exploratory comparisons condition on the fitted curves and assume
independence across groups. Players can appear in multiple groups. The
roster was selected retrospectively, and the two samples can overlap.
We analyze them separately. These results measure predictive accuracy
within the samples. They cannot tell us how often Carlsen would win
if chess rules eliminated draws.
