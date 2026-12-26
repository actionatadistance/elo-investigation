# Do draws hide the size of a great chess player's edge?

Magnus Carlsen's simulated rating reaches **2,963 in December 2026** if
we ignore draws for him alone from January 2016. His [published standard
rating](https://ratings.fide.com/profile/1503014/chart) was **2,804**.
The replay keeps the opponents, their event ratings and every game result
fixed. It starts at 2,844 and peaks at **3,031 in September 2022**.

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
list at 2,830 and the 62 games since then only get him to **2,836** with
draws ignored. Also, the December 2026 list includes 11 games of
45 minutes plus 30 seconds per move that FIDE rated as standard. Stop
before that event and the comparison is **2,970 vs 2,823**.

**What rating fits his results across the whole decade?**
Fit one constant rating to Carlsen's 186 wins and 25 losses in 2016–2025,
against the opponents he actually beat or lost to, and the result is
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

Against opponents rated 2700 or higher, Magnus Carlsen won **93 of 112
decisive games** in the 2016–2025 sample. He also drew 225 games. That gives
him **83.0% of the decisive games** and **60.98% of all available points**.

[FIDE's ratings](https://handbook.fide.com/chapter/B022024) implied 205.73
points across those 337 games. Carlsen scored 205.5. The point total came
remarkably close to the forecast, even though he won almost five games for
every one he lost.

### What changes as the opposition gets stronger?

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

A stronger test would compare several top players with peers facing similar
rating gaps and colors. Fit separate win, draw and loss probabilities on
earlier events, then check whether they predict points better than Elo in
later events. That would distinguish a more informative description of
dominance from a better forecast.

## Reproduce the results

Use Python 3.10 or newer. The [484-game sample](data/carlsen.csv) and
[28 additional games](data/carlsen_2026.csv) are included.
The analysis and tests run offline with the standard library.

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
python3 -m unittest -v
```

`analyze.py` covers 2016–2025. Its filters combine with the default 2700 minimum. `Δ pts` is the difference
between actual and expected tournament points. See the
[data notes](data/README.md) for the calculation, sources, rounding check and how to rebuild the CSV.
