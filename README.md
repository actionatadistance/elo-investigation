# Do draws hide the size of a great chess player's edge?

Magnus Carlsen's simulated rating reaches **2,963 in December 2026** if
we ignore draws for him alone starting in January 2016. His [published standard
rating](https://ratings.fide.com/profile/1503014/chart) was **2,804**.
The replay keeps the opponents, their event ratings and every game result
fixed. It starts at 2,844 and peaks at **3,031 in September 2022**.

![Monthly ratings for Carlsen under three treatments of draws](figures/carlsen.svg)

## Follow the top 20 month by month

[**All 20 charts from 2016**](RATINGS.md) · [**FIDE reports only from July 2021**](FIDE.md) · [Download tracker and data (ZIP)](https://github.com/actionatadistance/elo-investigation/archive/refs/heads/main.zip) · [Monthly CSV](data/top20_history.csv)

Unzip the download and open `tracker.html` in a browser. Choose a player
and drag across the chart. The table follows the selected month. Switch
to **Two players** to follow the published and simulated lead between
any pair, or **Compare gaps** to see how one player compares with the
other 19. Each view works offline.

**[Final Elo test](FINAL_ELO.md)** applies the selected month's ratings
to every game since the replay began. For example, Keymer scored 41
points in 79 games in the 2026 replay. Freezing his final published
2,750 gives 41.77 expected points. His simulated 2,763 gives 43.17.
These ratings already include results from those games.

From January 2016, Carlsen's **+159** gap is the largest of the 20.
The median of the other 19 is **+71**. Starting everyone again in January
2026 gives a different picture. Carlsen gains **21** points and Caruana
gains **44**. The long replay carries forward Carlsen's earlier advantage.

**Coverage.** The published ratings and all of Carlsen's games are from
FIDE. The early peer comparison is provisional. It uses tournament
archives for 487 of the 1,350 active player-months. In the
[July 2021 replay](FIDE.md), all 6,265 player results come from
individual FIDE reports. Carlsen gains **94** points and Caruana gains
**95**. Carlsen's 12-point lead becomes 11.

![Carlsen’s gap over time alongside the other 19 players and their median](figures/top20-gap.svg)

## What the gap means

**How much does that say about strength?** A draw still earns half a point.
In 337 games against 2700+ players in 2016–2025, he won **83% of the
decisive games**. Yet he scored **205.5 points against 205.73 expected**.
Ignoring draws measures how often he wins when somebody wins. It cannot
tell us what his drawn games would have become under different rules.

In a [test on 6,030 later player results](RATINGS.md#which-rating-predicted-later-results-better),
the published rating predicted game scores more accurately than the
no-draw replay for **19 of the 20 players**. That test kept each
opponent's published rating fixed.

For [898 games between the 20 players](SIGNIFICANCE.md), we could use
simulated ratings on **both** sides. Published ratings gave **2.67% lower
mean squared error**. The two-sided p-value is **0.00058** when grouping
games by FIDE event. The result is less certain when varying the roster.
The 592 draws account for 82% of the observed error reduction.

[Carlsen against the December 2026 top 20](TOP20.md) covers 207 meetings
with the other members of that list, including a 7–31–1 record against
Fabiano Caruana.

## Can Elo predict the draw itself?

[FIDE's table](https://handbook.fide.com/chapter/B022024) gives a
100-point favorite **0.64 expected points**. Many combinations of wins,
draws and losses give that score. A separate [draw forecast](DRAWS.md)
puts the chance of a draw at **37%** for 2100 vs 2000 and **55%** for
2700 vs 2600.

Across 72,007 later tournament games, using both rating level and gap
reduced draw-probability error by **4.3%** compared with the historical
draw rate. Among 226 later games between the top 20, neither published
nor simulated gaps beat that group's historical draw rate.
The [game-by-game breakdown](DRAW_BREAKDOWN.md) shows where published
gaps beat simulated gaps in 2026 and how that comparison changed over
five years.

## Does the same pattern show up for other players?

In a [replay of the wider tournament field](OTHER_SAMPLES.md), **all 166
players who started at 2600+ and played at least 20 games** finished higher
when draws were ignored. The median gain was 43 Elo compared with counting
draws on the same schedule. In their 4,208 meetings with one another,
the average gap grew by just 1.2 points. Across the entire field,
counting draws reduced error by 2.44% when we used both players' final
ratings to score every game.

In a [test with two separate rating pools](POOL_REPLAY.md), each player
faced the opponent's rating from the same simulation. Counting draws
reduced error on the probability of winning a decisive game by **1.26%**
across 34,094 later decisions. The evidence was inconclusive for the
405 decisions between established 2600+ players.

We checked [197,442 long games](data/broadcasts.csv.gz) from
[Lichess tournament broadcasts](https://database.lichess.org/#broadcasts).
Both players had to match a [FIDE standard rating list](https://ratings.fide.com/download.phtml).
In 40,406 games the favorite led by 75–124 points. Giving each exact gap
and color equal weight lets us compare favorites with the same advantage.

![Win, draw and loss percentages at five levels of opposition](figures/comparison.svg)

At the top, the favorite **lost much less often**. Wins also became
less frequent. More draws left the share of points nearly unchanged.
From the lowest to the highest group, the favorite went from winning
**66.6% to 74.1%** of decisive games while scoring **60.4% to 60.5%**
of the points. The FIDE table implies 63.6% across these matched gaps.
Favorites underperformed that benchmark at every level in this sample.

We also tested predictions on **72,007 later games**. A model that
estimated draws and decisive wins separately predicted points about as
well as a model fitted directly to points. The model trained on decisions
alone had the lowest prediction error on decisive games and the highest
error across all games.

In a separate [Lichess online sample](data/online.csv.gz), 147 of 2,555
classical games with the same nominal gap ended in draws (5.8%).
Online Glicko-2 ratings and time controls differ from FIDE's.
See the [study and public data sources](STUDY.md) for sample selection,
uncertainty and the test on later games.

## What if a draw counted less?

These are monthly replays of 512 games, including 194 wins, 287 draws and
31 losses. The weight scales how much a draw changes Carlsen's rating. A win
or loss always counts in full.

| Draw weight | December 2025 | December 2026 | Peak in replay |
|--:|--:|--:|--:|
| 100% (normal) | 2,840 | 2,804 | 2,882 |
| 75% | 2,858 | 2,822 | 2,896 |
| 50% | 2,885 | 2,848 | 2,917 |
| 25% | 2,929 | 2,892 | 2,962 |
| 0% | 3,001 | 2,963 | 3,031 |

The result depends on when the experiment begins. Start on the January 2024
list at 2,830 and the 62 games since then get him to **2,836** with
draws ignored. Also, the December 2026 list includes 11 games of
45 minutes plus 30 seconds per move that FIDE rated as standard. Stop
before that event and the comparison is **2,970 vs 2,823**.

**What rating fits his results across the whole decade?**
Fitting a single rating to his 186 wins and 25 losses in 2016–2025 gives
**3,049**. Count all 273 draws as well and it is **2,846**. Extending
the fit through December 2026 gives **3,018** and **2,839** respectively.
A constant performance estimate ignores the order of the games. A monthly
replay starts from an actual rating and adjusts after each list.

All these estimates keep other players on the ordinary FIDE scale.
The experiment can quantify how much draws narrow the gap in points.
It cannot identify a unique underlying strength, reconstruct a world
where every game must end in a win or loss, or say how the entire
rating pool would change under new rules.

## Carlsen against elite opposition in 2016–2025

Each row includes every opponent at or above the indicated rating, so the
groups overlap. The last two columns compare points per game.

| Opponents | Games | Wins / draws / losses | Draw rate | Decisive games won | Score | FIDE expected |
|:--|--:|--:|--:|--:|--:|--:|
| All | 484 | 186 / 273 / 25 | 56.4% | 88.2% | 66.63% | 66.77% |
| 2700+ | 337 | 93 / 225 / 19 | 66.8% | 83.0% | 60.98% | 61.05% |
| 2750+ | 254 | 64 / 176 / 14 | 69.3% | 82.1% | 59.84% | 59.32% |
| 2800+ | 54 | 8 / 44 / 2 | 81.5% | 80.0% | 55.56% | 54.00% |

The 2800+ row shows how much the draws matter. Keep those 44 draws and turn
both losses into wins. Even a 10–0 record in decisive games would yield just
32 of 54 points, or **59.26%**. Only ten games inform that row's decisive win
rate, and 30 of the 54 games were against Fabiano Caruana.

## What does “real Elo” mean?

Classical Elo predicts points. A win earns one, a draw earns half and a loss
earns zero. If `d` is the draw rate and `q` is the share of decisive games
won, the arithmetic is exact.

```text
point share = 0.5 + (1 - d) × (q - 0.5)
```

For an illustration, hold an 8–2 record against a single opponent fixed.
[FIDE's conversion table (§8.1.1)](https://handbook.fide.com/chapter/B022024)
shows how the same ten decisive games translate into different rating gaps
as the number of draws grows.

| Record | Point share | Equivalent gap |
|:--|--:|--:|
| 8 wins, 0 draws, 2 losses | 80% | +240 Elo |
| 8 wins, 10 draws, 2 losses | 65% | +110 Elo |
| 8 wins, 40 draws, 2 losses | 56% | +43 Elo |

These are score equivalents for a hypothetical matchup. A player's actual
rating change also depends on the starting ratings and the update factor.
The arithmetic holds whether or not perfect chess is a draw. In an all-draw
match, both players score 50% and there is no decisive win rate to estimate.

**Does that mean Elo underrates Carlsen?** His total against 2700+ opponents
fell 0.23 points short of the forecast. The sample cannot tell us how
often he would win if draws were impossible. Excluding draws selects a
different set of games.
Ratings also update after results, so a close fit over a decade can hide
shorter stretches of underprediction. For example, in 2019 he went 23–41–0
against 2700+ opponents and scored 43.5 points against an expected 40.09.

## Reproduce the results

Use Python 3.10 or newer. The analysis, figures and tests run offline
with the standard library. The two Carlsen files contain
[484 games from 2016–2025](data/carlsen.csv) and
[28 additional games in 2026](data/carlsen_2026.csv).

```sh
python3 counterfactual.py                # Ignore draws from January 2016
python3 counterfactual.py --through 2025-12
python3 counterfactual.py --draw-weight 0.5
python3 counterfactual.py --start-year 2024
python3 counterfactual.py --history       # CSV, one row per active list
python3 analyze.py                       # 2700+ opponents, split by color
python3 analyze.py --min-rating 0        # all opponents
python3 analyze.py --min-rating 2800
python3 analyze.py --year 2019
python3 analyze.py --opponent Caruana
python3 analyze.py --event 205801        # 2018 world championship, classical only
python3 analyze.py --years 2016 2023 --min-rating 2600 --gap 75 124
python3 compare.py                       # Matched tournament comparison
python3 compare.py --resamples 2000      # Reweight whole broadcasts
python3 compare.py --source online       # Separate online Glicko-2 sample
python3 forecast.py                      # Predict points in 2026
python3 draws.py                         # Predict the chance of a draw in 2026
python3 draw_breakdown.py                # Compare draw forecasts by player, gap and year
python3 top20.py                         # Published vs simulated for each player
python3 top20.py --history --player Caruana
python3 top20.py --history --draw-weight 0.5
python3 top20.py --effects               # Break down each player's rating gap
python3 evaluate_top20.py                # Test the ratings on later games
python3 final_ratings.py                 # Apply the last ratings to the whole replay
python3 final_ratings.py --peers         # Freeze both players in top-20 pairings
python3 sample_replay.py                 # Rescore both Lichess samples
python3 sample_shifts.py                 # Compare the two replays on identical games
python3 sample_checks.py                 # Check draw probabilities and later games
python3 pool_replay.py                   # Update both players inside each rating pool
python3 paired_forecasts.py              # Compare published and simulated pairs
python3 paired_forecasts.py --flips 1000000  # Swap model labels by event
python3 build_tracker.py                 # Refresh tracker.html and the chart grid
python3 charts.py                        # Refresh the Carlsen and comparison figures
python3 -m unittest -v
```

`analyze.py` defaults to 2016–2025 against 2700+ opponents. The year filters
use event start dates. `counterfactual.py` defaults to the December 2026
rating list. See the [Carlsen data notes](data/README.md) for the calculation
and [2018 rounding check](data/README.md#why-the-rounding-convention-changes-in-2018), and the [study](STUDY.md) to rebuild
the larger samples.

The broadcast comparison uses adapted [Lichess broadcast data](https://database.lichess.org/#broadcasts)
under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## A separate chess variant

In [Either Side](either-side/), a draw sends the players backward through
their game. They vote on where to resume, may swap colors, and must try a
new move. The [one-page rules](either-side/either-side.pdf) illustrate a
rook ending you can play through.
