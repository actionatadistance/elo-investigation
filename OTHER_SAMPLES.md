# What happens if we ignore draws in 197,442 tournament games?

**All 166 players who started at 2600+ and had at least 20 games finished
higher when we ignored draws.** The median gain was 43 Elo compared with
counting draws on the same schedule. In their 4,208 games against one
another, the average absolute gap rose just 1.2 points, from 57.0 to 58.2.
Most of the increase was common to both sides.

Across the whole field, **counting draws gave the closer fit** when we
replayed the same games and froze both players at the end. It reduced
mean squared error by 2.44%, from 0.114912 to 0.112109. The test gives
each of the 197,442 games one vote, including every draw.

[Changes in Elo and gaps](data/sample_shifts.csv) · [Scores by group](data/sample_ratings.csv) · [Original 20 players](data/broadcasts_top20.csv) · [Draw probabilities and later games](data/sample_checks.csv)

## How one final rating fits each player's games

Run each player's simulation once. Reuse the resulting final rating for
**every** game they played, as in the [original final Elo test](FINAL_ELO.md).
For this table each opponent keeps their historical rating. Each game
can therefore appear twice, once from each player's perspective.

* **Published** uses the December 2026 FIDE standard rating throughout.
* **Count draws** and **Ignore draws** start from the same first observed
  rating and update against the same opponents on the same broadcast games.
  Only the latter omits draws from rating updates. Both score them afterward.

Each entry is the mean squared error (MSE) of expected points against
1 for a win, ½ for a draw and 0 for a loss. Lower is better. The last
column compares the published rating with the replay ignoring draws,
using each player's own MSE. The pooled columns weight every result equally.

| Players and outcome | Results | Published | Count draws | Ignore draws | Players favoring published / ignoring / tied |
|:--|--:|--:|--:|--:|--:|
| All players, all results | 394,809 | 0.117969 | **0.116281** | 0.118047 | 8,963 / 8,040 / 1,075 |
| Draws | 152,490 | **0.032310** | 0.032324 | 0.038320 | 8,715 / 4,808 / 785 |
| Decisive | 242,319 | 0.171874 | 0.169114 | **0.168219** | 7,223 / 9,070 / 1,142 |
| **2600+, 20+ games** | **21,929** | 0.087326 | **0.087139** | 0.091432 | **153 / 13 / 0** |
| Draws | 11,155 | **0.023264** | 0.023514 | 0.037068 | 164 / 2 / 0 |
| Decisive | 10,774 | 0.153655 | 0.153015 | **0.147718** | 27 / 139 / 0 |
| Original top 20, all results | 2,407 | 0.089530 | **0.089019** | 0.091890 | 19 / 1 / 0 |

Published and ignoring draws are nearly tied in the full field. The
published advantage rises to **4.49%** for the 2600+ group. It remains
when we remove the original top 20 from this group (136 of 148 favor
published) or restrict it to the 67 players with 80–100% coverage by
game count (63 favor published). The splits by outcome use hindsight.
A draw in this table rewards the rating that gets closer to half a point.

### Why the effect changes with strength

A 100-point favorite expects 0.64 points under the
[FIDE table](https://handbook.fide.com/chapter/B022024). A draw costs
that favorite 1.4 Elo before rounding at K = 10. Ignoring the draw also
removes the underdog's gain. The high-rated players in these broadcasts
were usually the favorites. On 11,155 drawn results in the 2600+ group,
they were rated higher 8,268 times, lower 2,841 times and equal 46 times.

| First observed Elo, 20+ games | Players | Higher if draws ignored | Median change | Published MSE | Count draws MSE | Ignore draws MSE |
|:--|--:|--:|--:|--:|--:|--:|
| 2000–2199 | 2,130 | 114 | −26 | 0.134405 | **0.130887** | 0.133792 |
| 2200–2399 | 1,900 | 939 | 0 | 0.121689 | **0.120414** | 0.120970 |
| 2400–2499 | 712 | 626 | +15.5 | 0.105596 | **0.105304** | 0.106588 |
| 2500–2599 | 336 | 325 | +28 | 0.097058 | **0.096827** | 0.099777 |
| 2600+ | 166 | 166 | +43 | 0.087326 | **0.087139** | 0.091432 |

The change is the difference **between replays**, measured at the
end. A player can benefit from ignoring draws and still finish below
their starting Elo. All 5,244 repeat players enter the change columns.
One 2400–2499 player lacks a closing FIDE rating, leaving 5,243 for
the three-way MSE comparison. Playing schedules differ by band.

## The Carlsen exception

Carlsen was the only one of the [original 20](data/broadcasts_top20.csv)
whose final no-draw Elo beat final published Elo on the broadcasts.
It was close, and counting draws on those same 42 games fit best.

| Carlsen's 42 broadcast games | Frozen Elo | Expected points | Actual | MSE |
|:--|--:|--:|--:|--:|
| Published | 2,804 | 26.13 | 27.5 | 0.104655 |
| Count draws | 2,828 | **27.40** | 27.5 | **0.104167** |
| Ignore draws | 2,842 | 28.14 | 27.5 | 0.104400 |

**The missing games reverse the result even if we leave both numbers
alone.** Each of the 42 matches a unique FIDE result by both opening
ratings, color and outcome. In the other 20 games Carlsen scored 11
points. His 2,804 expected 12.72 and his 2,842 expected 13.69. Over
all 62 games the same ratings give MSE of **0.100831** and **0.104556**.
Eleven missing games came from the [shorter Budapest event](data/README.md#the-2026-extension).

Replaying the complete FIDE reports instead, from the January 2024 list,
gives Carlsen **2,836** without draws and MSE of 0.103463. Published
still wins. For Vincent Keymer the broadcasts give 2,785 versus 2,750
published. He scored 106.5 in 178 games against 114.14 expected without
draws and 106.12 at his published endpoint.

## What if we freeze both players?

Both independently replay against historical opposition. In the scoring
pass, compare final published against final published, or use the same
replay method for both. Use the raw Elo gap and count each game once.

| Games with both published endpoints | Games | Published | Count draws | Ignore draws |
|:--|--:|--:|--:|--:|
| All | 197,367 | 0.114960 | **0.112119** | 0.114921 |
| Draws | 76,226 | **0.029536** | 0.030044 | 0.041002 |
| Decisive | 121,141 | 0.168712 | 0.163763 | **0.161433** |
| Both 2600+ with 20+ games | 4,208 | 0.085891 | **0.085251** | 0.085863 |
| Both on the original roster | 378 | **0.084816** | 0.084956 | 0.085674 |

Ignoring draws narrowly edges published in the full field by **0.034%**.
The advantage on wins and losses almost exactly offsets the disadvantage
on draws. The comparison with the replay counting draws is more informative
about draw weight because both replays see identical schedules.

## Can the ratings predict later games?

The tests above describe the same games used to produce the ratings.
For a separate check, freeze both players **before** the test games.
Replay the 119,863 earlier games from 2024–25 and compare with the January
2026 published list. From the [72,007 later games](STUDY.md#which-model-predicts-later-games)
with original gaps up to 400 and new broadcast names, 57,189 have both
earlier histories and January ratings. No 2026 game updates either replay.

| Later games, both frozen | Games | Published | Count draws | Ignore draws | p, published vs ignoring |
|:--|--:|--:|--:|--:|--:|
| Expected points, MSE | 57,189 | **0.123500** | 0.126834 | 0.130855 | <0.001 |
| Both 2600+ with 20+ prior games | 1,116 | **0.090425** | 0.090654 | 0.090710 | 0.60 |
| Probability of a draw, Brier | 57,189 | **0.231864** | 0.233148 | 0.234382 | <0.001 |
| Both 2600+ with 20+ prior games | 1,116 | 0.230854 | 0.230685 | **0.230125** | 0.39 |

Published ratings reduce point error by **5.62%** against ignoring draws
in the larger test. The absolute MSE difference is 0.00736, with a 95%
interval of 0.00664 to 0.00807. Counting draws on the same earlier games
also helps, with a difference of 0.00402 (0.00372 to 0.00432). Among
the 1,116 high-rated pairings, the published advantage is only 0.00028
(−0.00079 to +0.00136). The evidence there is inconclusive.

The 5.62% comparison mixes schedule coverage and draw treatment. The
[two-pool test](POOL_REPLAY.md) gives both simulations the same games
and updates both sides against opponents within their own pool. Counting
draws gives 3.26% lower point error with the standard table and 1.08%
lower error when we calibrate each rating scale separately.

### All scores or decisive games?

The **5.62%** reduction in mean squared error covers **all 57,189
games**, with a draw worth half a point. Keep the ratings and expected
points fixed and split the results after play. Draws account for 66%
of the total reduction in squared error. Published Elo also does better
on decisive games alone, with **2.24% lower error**. This reverses the
decisive-game result from fitting the same games used in the replay.

| Later results, both frozen | Games | Published MSE | Count draws MSE | Ignore draws MSE | p, published vs ignoring |
|:--|--:|--:|--:|--:|--:|
| Drawn | 23,095 | **0.035733** | 0.039931 | 0.047768 | <0.001 |
| Decisive | 34,094 | **0.182952** | 0.185701 | 0.187138 | <0.001 |
| Both 2600+ with 20+ prior games, drawn | 711 | 0.006668 | **0.006069** | 0.006446 | 0.47 |
| Both 2600+ with 20+ prior games, decisive | 405 | **0.237465** | 0.239148 | 0.238639 | 0.44 |

For a simple winner pick, choose the side with higher expected points
and award half credit when expectations are equal. On the 34,094 decisive
games, published ratings picked the winner **73.70%** of the time versus
**72.23%** ignoring draws. This check uses the original forecasts without
fitting a separate model for who wins given a decisive result.

### Predicting a draw itself

**Draw probability** scores a draw as 1 and either win as 0. Fit separate
[logistic curves](DRAWS.md) on 2024–25 opening gaps for each method, then
substitute its frozen ratings. The Brier scores above use absolute gap and the lower
player's rating band on each scale, extending the bottom band below 2000.
Gap alone favors published in the elite subset, but all three gap-only
Brier scores there exceed the 0.25 from predicting 50% every time.
Adding level improves all three. On the original 197,367 same-session
games, the level-and-gap Brier scores are 0.224477 published, 0.223613
counting draws and 0.225908 ignoring draws.

Intervals and two-sided tests pair the errors on each later game and
cluster by broadcast name (1,265 overall, 89 in the elite subset).
The [results file](data/sample_checks.csv) also drops every appearance
of each player in turn with forecasts held fixed. This jackknife gives
p < 0.001 overall and p = 0.73 for elite points. These are separate
sensitivity checks, conditional on training, with no correction for
exploring multiple groups. Players repeat, and broadcast names can span
several events. We assign no predictive p-value to the same-session fit.

## How complete are the schedules?

The [Lichess broadcasts](https://database.lichess.org/#broadcasts)
cover January 2024 through November 2026. Both ratings match a standard
[FIDE list](https://ratings.fide.com/download.phtml) from the game month
or the previous month, and both opening clocks have at least 75 minutes.
The [selection rules](STUDY.md) omit many games. Some tournament games
may also fall outside a FIDE reporting period or never be rated.

The 394,884 player results amount to 19.2% of the 2,059,677 games listed
across these players' February 2024 through December 2026 FIDE reports.
The median ratio for the 166 players starting at 2600+ with at least 20
games is 76.8%. This is a coverage proxy. Counts alone cannot identify
the missing games, and 31 players have ratios above 100%. We keep
18,078 of 18,089 players with a December rating for official comparisons.
The replay-only calculations retain everyone.

The [replay](sample_replay.py) keeps historical opponents fixed, groups
updates by matched list month, uses the player's listed K and applies
the [700 limit](https://handbook.fide.com/chapter/B022024) to that month's
observed count in both runs. Use each broadcast within a matched month
as an event for the 400-point rule. Remove draws before assigning a single
cap when required during the no-draw replay. Score the full event before
splitting outcomes. These approximations let us compare draw weights on
the same games. Official FIDE ratings use additional games and exact
reporting dates. Tournament broadcasts include some of the original
FIDE games, so the two samples overlap.

### Online classical games

This [separate sample](STUDY.md) spans about 17 hours on November 1, 2026.
It has 13,265 games, 744 draws and 10,605 accounts. Only 31 accounts
played 20 or more games. In the two replays we apply a fixed K = 10
Elo update after each sampled game, starting from the first displayed
rating. With both players frozen, counting draws yields MSE **0.224496**
versus **0.224588** ignoring them, a 0.04% difference.

[Lichess uses Glicko-2](https://lichess.org/page/rating-systems). The
last displayed rating plus its reported change is available for 10,579
accounts. With both platform endpoints available (13,242 games), those
ratings have much lower retrospective error at 0.164601. They use a
different update system and can heavily reflect the very last result.
The online comparison offers little evidence about elite FIDE chess.

## Reproduce offline

Python 3.10+ and the standard library suffice. The [data notes](data/README.md#linking-repeat-players)
describe the extra columns and the optional raw rebuild.

```sh
python3 sample_replay.py > data/sample_ratings.csv
python3 sample_replay.py --roster > data/broadcasts_top20.csv
python3 sample_replay.py --players broadcasts > /tmp/player-results.csv
python3 sample_shifts.py > data/sample_shifts.csv
python3 sample_checks.py > data/sample_checks.csv
python3 final_ratings.py --start 2024-01 --player Carlsen
python3 -m unittest -q
```

The broadcast data and analysis adapt [Lichess broadcasts](https://database.lichess.org/#broadcasts)
by Lichess and contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Changes include filtering games, linking players to public ratings and
calculating replay results. The [online games](https://database.lichess.org/#standard_games)
are available under [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
