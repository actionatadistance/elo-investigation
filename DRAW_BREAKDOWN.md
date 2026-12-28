# Where did published ratings help predict draws?

**In 46 close games where the simulation made the players look even
closer.** The published gap was under 50 points and the simulated gap
was smaller. Half the games were drawn. Both models overestimated the
draw rate, but the published forecast was less confident. The simulation
had lower error across the other 180 games.

[All 226 forecasts, sorted by contribution](data/draw_forecasts.csv) · [How the models were fitted](DRAWS.md#what-about-the-top-20) · [Code](draw_breakdown.py)

## The 2026 test

Both models forecast a draw probability above 60% in every game. At a
50% cutoff they would both call every game a draw and get 139 right.
The difference comes entirely from how much probability each assigned.

We score a draw as 1 and either win as 0. Each game's contribution is
the simulated forecast's squared error minus the published forecast's
squared error. **Positive numbers favor published.** Summing contributions
shows how much each group added to the net result. The sums can offset
one another, so a single group can contribute more than the net gain.

| Absolute published gap | Games | Drawn | Mean published forecast | Mean simulated forecast | Total error saved |
|:--|--:|--:|--:|--:|--:|
| Under 50, simulation narrowed the gap | 46 | 50.0% | 68.7% | 71.1% | **+0.47904** |
| Under 50, gap unchanged or wider | 132 | 62.9% | 69.5% | 68.6% | −0.18704 |
| 50 or more | 48 | 68.8% | 65.2% | 65.0% | −0.02436 |
| **All** | **226** | **61.5%** | **68.4%** | **68.3%** | **+0.26764** |

Within the first row, published gained **0.79818** on 23 decisive games
and gave back **0.31914** on 23 draws. Dropping the 50-point cutoff gives
a similar picture. In all 55 games where the simulation narrowed the gap,
published saved 0.46402 in total. In the other 171 it lost 0.19638.

Across all 226 games, the mean advantage was **0.001184** per game
(0.49% of simulated Brier error). The [event-grouped test](DRAWS.md#what-about-the-top-20)
gave **p = 0.199** and a 95% interval of −0.00067 to +0.00304.
Simply forecasting the training draw rate did slightly better than either
curve. We looked for concentrations after seeing these outcomes, so the
subgroups are exploratory.

## Which players and events?

The 139 draws supplied **51.3%** of the net saving. The other **48.7%**
came from 87 decisive games. The split looks very different by player.

| Selected player | Games | Draws | Saved on draws | Saved on decisions | Total saved |
|:--|--:|--:|--:|--:|--:|
| Vincent Keymer | 46 | 28 | +0.10961 | +0.20576 | **+0.31538** |
| Jorden van Foreest | 35 | 16 | −0.06387 | +0.30219 | +0.23832 |
| Javokhir Sindarov | 33 | 20 | +0.05023 | +0.11345 | +0.16368 |
| Magnus Carlsen | 15 | 9 | +0.06507 | −0.10508 | **−0.04001** |
| Fabiano Caruana | 42 | 23 | **+0.29952** | −0.37620 | −0.07668 |
| Arjun Erigaisi | 19 | 11 | −0.02218 | −0.13460 | −0.15678 |

Each player row includes all their games. Rows overlap. Of the fixed
December 2026 top 20, 18 played at least one other member in this test.

* **Keymer** was the only player whose removal reversed the overall
  comparison. Holding forecasts fixed, the other 180 games favored
  simulated by 0.000265 per game. Only 13 of his 46 games were in the
  46-game group above.
* **Caruana** had the largest total gain on draws alone. His 19 decisive
  games erased it. On Carlsen's games, simulated also finished ahead.
* **Keymer and van Foreest** played four times, with one draw. Those
  four games contributed +0.13572, about half the small net advantage.
  Removing any one of the 85 pairs still left published ahead.
* The largest gains by event were [Super Chess Classic Romania](https://ratings.fide.com/report.phtml?event=476659&t=0)
  (+0.09279) and [Norway Chess](https://ratings.fide.com/report.phtml?event=478622&t=0)
  (+0.09107). The [Candidates](https://ratings.fide.com/report.phtml?event=474886&t=0)
  favored simulated by 0.06253. Dropping any one of the 25 FIDE event
  IDs left published ahead.

## Does it repeat?

We repeated the exercise with a new fit each January, using only games
reported by that list. We then scored games from events starting that
year. The group in the last column uses the same under-50 and narrower
simulated gap rule each year.

| Year | Earlier games | Test games | Mean error saved, all games | Draws in group | Mean error saved in group |
|:--|--:|--:|--:|--:|--:|
| 2022 | 36 | 129 | −0.000790 | 19 / 31 | −0.000433 |
| 2023 | 165 | 197 | −0.001109 | 31 / 41 | −0.001043 |
| 2024 | 362 | 149 | −0.000206 | 16 / 27 | +0.004993 |
| 2025 | 511 | 161 | +0.000174 | 25 / 28 | −0.007941 |
| 2026 | 672 | 226 | +0.001184 | 23 / 46 | +0.010414 |

Across **862 games**, published and simulated were nearly tied. The
mean Brier scores were **0.228386** and **0.228322** respectively.
The first year had little training data. Starting in 2023 instead yields
a similarly small difference, +0.000064 per game in favor of published.
The roster is retrospective and training years overlap. This is a check
on stability, with no claim of independent annual replications.

## Two other comparisons

* The [earlier points test](SIGNIFICANCE.md) asked how closely the
  forecast matched ½ on games that ended in a draw. Carlsen or Caruana
  played in 168 of the 592 draws (28.4%). Those games accounted for
  **66.2%** of the reduction in squared point error on draws, counting
  their head-to-head games once (1.1377 of 1.7175).
* In the [72,007 broadcasts test](DRAWS.md#how-much-did-the-ratings-improve-the-forecast),
  the 4.30% improvement compares **rating level and gap with a constant**.
  Gaps under 50 and gaps of 300–400 together supplied 51.3% of the saving
  in 23.9% of games. The biggest saving per game by rating band was
  0.05635 with both players at 2600 or higher. That sample has no
  simulated opponent ratings.

## Reproduce offline

The report lists every player, pair and event. The CSV gives each game
one row, including repeated matchups. Run with Python 3.10 or later.

```sh
python3 draw_breakdown.py
python3 draw_breakdown.py --games > data/draw_forecasts.csv
python3 -m unittest -q
```
