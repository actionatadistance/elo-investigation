# Does using published opponents skew the result?

**Counting draws still helped across the full field when both players
updated inside their own simulation.** On 34,094 later decisive games,
counting draws gave **1.26% lower error on the probability of winning**
after calibrating the two scales separately. On the 405 decisive games
between established 2600+ players, the difference was inconclusive
(p = 0.93).

[Results and uncertainty](data/pool_replay.csv) · [Code](pool_replay.py) · [Earlier comparison](OTHER_SAMPLES.md#can-the-ratings-predict-later-games)

## What changed?

If both players move from 2700 to 2750, their rating gap stays zero.
Comparing one player's 2750 with the other's old 2700 creates a 50-point
advantage. Under the [FIDE table](https://handbook.fide.com/chapter/B022024)
that changes expected points from 0.50 to 0.57.

The earlier **5.62%** result already used **two published ratings or two
simulated ratings** to score each game. It still combined two differences.
The published list covered additional games, and the simulated updates
used historical published opponents. That comparison cannot isolate the
effect of counting draws.

We now start two rating pools with identical players, first ratings and
schedules. In each pool both players face their opponent's rating from
**that pool** at the start of the month. Every player updates simultaneously
at month end. One pool counts draws at half a point. The other skips them
during updates. Both keep the same monthly K factors and game counts for
the K limit. The [event and rounding rules](OTHER_SAMPLES.md#how-complete-are-the-schedules)
are unchanged.

Both pools replay 119,863 games involving 14,297 players from 2024–25.
Freeze all ratings, then score the same 57,189 later games as before.
The following percentages measure the reduction in mean squared point
error relative to the corresponding no-draw replay. All three rows use
the same lookup table for expected points.

| Comparison | All 57,189 games | 34,094 decisive games |
|:--|--:|--:|
| Published vs no-draw replay with historical opponents | 5.62% | 2.24% |
| Two replays on identical games, historical opponents | 3.07% | 0.77% |
| Two replays on identical games, both sides updating within each pool | **3.26%** | **0.79%** |

The first two rows come from [the earlier test](data/sample_checks.csv).
Each row uses its own denominator. The last row also picked the winner
correctly **72.55% vs 72.10%** of the time, scoring equal expected points
as half a correct pick.

## A rating gap can mean different things on different scales

To test who wins given a decisive game, we estimate that probability
directly. We also estimate expected points separately. We replay through
2024, freeze those ratings and use 43,624 new games in 2025 to learn
how each scale maps a signed gap to expected points. For the win model
we use only the 25,576 decisive games. Each model fits its own logistic
curve with an intercept for White and a slope per 100 Elo.

For example, White leading by 100 points implied a **74.4%** chance of
winning a decisive game on the scale counting draws, and **73.3%** on the
scale ignoring them. We hold those curves fixed, substitute the end-of-2025
ratings, then evaluate the predictions on the 2026 games.

| Later test | Games | Count draws | Ignore draws | p |
|:--|--:|--:|--:|--:|
| Expected points, MSE | 57,189 | **0.121882** | 0.123213 | <0.001 |
| White wins given a decision, Brier | 34,094 | **0.181593** | 0.183913 | <0.001 |
| Both 2600+, expected points | 1,116 | 0.086642 | 0.086420 | 0.57 |
| Both 2600+, White wins given a decision | 405 | 0.222248 | 0.222103 | 0.93 |

Lower errors are better. For the decisive win forecast, the difference
in Brier scores (ignoring minus counting) is **+0.00232**, with a 95%
interval of +0.00194 to +0.00270. The elite subset requires both players
to start at 2600+ with at least 20 training games each. There the
difference is **−0.00014** (−0.00339 to +0.00310). Both directions remain
plausible. These probabilities describe games in which someone wins.
They do not forecast whether the game will be decisive.

## Checks on the comparison

* **Reusing outcomes.** Scoring the original 73,307 decisive training
  games with the frozen ratings and the standard table favors ignoring
  draws (0.159320 vs 0.161064 MSE). The same two sets of ratings favor
  counting draws on later decisions (0.186245 counting vs 0.187720
  ignoring). The training comparison gives both pools hindsight.
* **Game selection.** Dropping the published 400-point gap cutoff and
  January list requirement gives 57,988 later games, including 34,806
  decisions. The calibrated win forecast still favors counting draws by
  1.26%. Both tests require earlier histories for both players and exclude
  broadcasts seen in training. The underlying [broadcast selection](STUDY.md#tournament-selection)
  still depends on published ratings and captures only part of each schedule.
* **Update size and prior ratings.** Freezing each player's initial K
  instead of using monthly values gives a 1.12% improvement on the
  calibrated decisive forecast. A common K of 20 gives 0.85%. Starting
  everyone at 2300 with K = 20 gives 1.97%, but substantially worse
  absolute predictions for both pools. On that equal start the raw
  decisive point comparison flips in favor of ignoring draws. The scale
  and the forecast target matter.
* **Uncertainty.** Paired two-sided tests and intervals group games by
  broadcast. Dropping all games of each player in turn gives p < 0.001
  overall and p = 0.95 for the elite decisive forecast. Both checks hold
  training fixed. We explored these alternatives after examining the
  original 2026 results, so this is a sensitivity analysis on a reused
  test set. The intervals do not account for exploring multiple variants.

Run `python3 pool_replay.py > data/pool_replay.csv` and
`python3 -m unittest -q` offline. See the [column definitions](data/README.md#rating-pool-comparison).

This analysis adapts [Lichess tournament broadcasts](https://database.lichess.org/#broadcasts)
by Lichess and contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Changes include filtering, linking ratings, replaying games and scoring forecasts.
