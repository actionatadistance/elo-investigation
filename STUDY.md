# Does a 100-point favorite look different at the top?

Across **40,406 tournament games** with a 75–124 point gap, favorites won
15,704, drew 17,737 and lost 6,965. That is 69.3% of the decisive games
and 60.8% of all points. The mix changes substantially by playing level.

The [final Elo test](OTHER_SAMPLES.md) links repeat players across the
full 197,442 games, replays their ratings with and without draws, then
scores every game at the resulting final ratings.

## Holding the gap and color constant

The table gives **raw game counts** and **adjusted percentages**. Within
each opponent band, group games by exact rating difference and the
favorite's color. Give each of the 100 combinations equal weight.
Average the win, draw and loss proportions separately. Then compute
`wins / (wins + losses)` and `wins + draws / 2` from those proportions.
This includes cells where every game was drawn.

| Lower rating | Games | Raw W / D / L | Draws | Won if decisive | Points |
|:--|--:|--:|--:|--:|--:|
| 2000–2199 | 14,049 | 5,861 / 5,266 / 2,922 | 37.49% | 66.64% | 60.40% |
| 2200–2399 | 17,110 | 6,755 / 7,527 / 2,828 | 43.92% | 70.54% | 61.52% |
| 2400–2499 | 5,970 | 2,068 / 3,055 / 847 | 51.09% | 71.34% | 60.44% |
| 2500–2599 | 2,488 | 777 / 1,433 / 278 | 57.87% | 74.77% | 60.43% |
| 2600+ | 789 | 243 / 456 / 90 | 56.38% | 74.05% | 60.49% |

The average of [FIDE table 8.1.2](https://handbook.fide.com/chapter/B022024)
over these exact gaps is 63.60%. The favorites earned fewer points in all
five groups. The largest change from bottom to top is in **losses**.
The chance of losing fell from 20.9% to 11.3%. Wins fell from 41.7% to
32.3%. Both changes push up the draw rate. A favorite can win less often
overall and still take a greater share of decisive games.

### How sensitive is this to the tournaments sampled?

The top band has 116 broadcast names and as few as two games in an exact
gap and color combination. To check how much the result depends on the
mix of broadcasts, draw one independent exponential weight of mean one per
broadcast name. Use that weight for all its games in both groups, recompute
the adjusted rates and repeat 2,000 times with seed 1729. Positive weights
keep every combination represented.

| 2600+ minus 2000–2199 | Difference in percentage points | Middle 95% of reweightings |
|:--|--:|--:|
| Draw rate | +18.89 | +15.46 to +23.02 |
| Share of decisive games won | +7.41 | +2.51 to +11.69 |
| Share of all points | +0.09 | −2.25 to +2.21 |

The point difference is small relative to that variation. These ranges
describe sensitivity within the observed sample. Players can recur across
events, one tournament can have several broadcast names, and the broadcasts
favor particular events and boards. Matching gap and color does not control
for age, tournament incentives, rating volatility, pairings or changes in the
pool. The comparison cannot isolate a causal effect of strength.

## Where Carlsen fits

Use the [Carlsen records](data/README.md) independently of the broadcast
sample. Keep Carlsen as the favorite by 75–124 points against opponents
rated at least 2600. These are actual results without cell weighting.

| Event years | Games | W / D / L | Decisive wins | Points | FIDE forecast |
|:--|--:|--:|--:|--:|--:|
| 2016–2023 | 144 | 47 / 89 / 8 | 85.5% | 91.5 | 91.36 |
| 2024–2026 | 27 | 5 / 16 / 6 | 45.5% | 13.0 | 16.92 |

The earlier period ends before the broadcast comparison and has exactly
72 games of each color. His 47–8 decisive record is striking even though
his total points matched the forecast closely. The second row overlaps the
broadcast years and includes the shorter Budapest games. It has just 11
decisions. Pooling the two rows would hide that change in results.

## Which model predicts later games?

[forecast.py](forecast.py) fits 117,423 games from 2024–2025 and scores
72,007 games from January–November 2026, including 44,220 decisions. Keep
gaps up to 400 so rating caps cannot distinguish the models. Exclude test
broadcast names seen before 2026. The test still includes repeat players.
This is a retrospective split by the PGN month.

Each fitted model gets separate coefficients in the five bands above.
Use a logistic curve with an intercept and the signed White rating
advantage divided by 100. The intercept accommodates White's advantage.
For the draw probability use the absolute rating gap. The four forecasts
are all expressed from White's side. A [separate evaluation](DRAWS.md)
tests the draw probability itself against a binary outcome.

* **FIDE table** uses the published expected points for the signed gap.
* **Direct points** fits 1 for a win, ½ for a draw and 0 for a loss.
* **Draws + decisions** estimates the probability of a draw `d` from all
  games and White's conditional win chance `q` from decisions. Predict
  `d / 2 + (1 − d) × q`.
* **Decisions alone** uses `q` directly. It answers the question of who wins
  given that someone wins.

The metric is mean squared error between the forecast and White's actual
points. Smaller is better. Compare models **within** a column, since the
two columns contain different sets of games.

| Forecast | All 72,007 games | 44,220 decisive games |
|:--|--:|--:|
| FIDE table | 0.123159 | 0.179299 |
| Direct points | **0.120462** | 0.180038 |
| Draws + decisions | 0.120504 | 0.180821 |
| Decisions alone | 0.128399 | **0.172526** |

On points, the model separating draws differed from the direct fit by
+0.000042 in mean squared error. The approximate 95% interval was
−0.000005 to +0.000090. Among the 1,262 test games with both players
at least 2600, the difference was −0.000271, with an interval of
−0.000545 to +0.000002. Neither gives a clear advantage for splitting
out draws. The two fitted point models also use color and playing level,
so their improvement over the table cannot be attributed to draws alone.

Intervals use the paired difference in squared error per game. Center it
on the test mean, sum within each broadcast and square the sums. With
`G` broadcasts and `N` games, the variance estimate is the sum of those
squares times `G / ((G − 1) × N²)`. Use 1.96 standard errors either side
of the difference. This treats broadcasts as independent and conditions
on the fitted models.

## Public data

| Source | Useful for | How it is used here |
|:--|:--|:--|
| [FIDE calculations](https://ratings.fide.com/profile/1503014/calculations) and [monthly lists](https://ratings.fide.com/download.phtml) | Standard ratings, event results and opponent ratings | Carlsen replay and tournament rating checks |
| [Lichess broadcasts](https://database.lichess.org/#broadcasts) | Monthly tournament PGNs, including mixed formats | Primary multi-player study |
| [Lichess standard games](https://database.lichess.org/#standard_games) | Rated online games across speeds | Separate online sample |
| [Chess.com PubAPI](https://www.chess.com/news/view/published-data-api) | Public account archives by month | Available for a future account-based sample, outside these estimates |

### Tournament selection

The [broadcast files](https://database.lichess.org/broadcast/) come from
January 2024 through November 2026, when both FIDE IDs are more often
available than in the older exports. The files include faster games and
variants. Here is the number left after each cumulative filter.

| Check | Games left |
|:--|--:|
| All records from 35 files | 973,423 |
| Standard initial position and a complete result | 904,149 |
| Two distinct FIDE IDs and both ratings at least 2000 | 319,787 |
| Each clock shows 75–180 minutes after that player's first move | 221,897 |
| Valid date in the archive month or preceding month, from 2024 onward | 208,658 |
| Both ID and rating pairs match the same eligible FIDE list | 197,577 |
| Remove duplicates | **197,442** |

The date is `UTCDate` with `Date` as fallback. It can reflect when a board
was set up. To allow events spanning months, accept the tagged month's
FIDE list or the preceding list. The list must also be in the archive
month or the previous month. Neither player can use a different list.
Duplicate keys combine the date, both IDs in color order and the moves
without clocks, comments, move numbers, annotation glyphs or result.

These are **long games with verified ratings**. Only the Carlsen replay
uses a sample checked against FIDE's official counts of standard games.
Clock tags can be wrong or missing. The opening clock check excludes
three Sigeman blitz tiebreaks carrying the classical time control. It
also excludes shorter FIDE-rated events such as the Budapest pilot.

For a cross-check, the filter retained 42 of Carlsen's 51 longer games in
the same years. All 42 matched the year, two ratings, color and outcome
in the Carlsen sample, counting repeats. Six missing Norway Chess games
had updated June ratings in the broadcast while the tournament used May
ratings. Three other 2025 games were absent from the filtered results.
Neither sample is added to the other.

### Online play

The first **2,000,000** complete PGNs from the November 2026 Lichess
standard export contain 13,954 labeled rated classical games. They meet
[Lichess's time-control definition](https://lichess.org/faq#time-controls)
of at least 1,500 seconds for initial time plus 40 increments. Exclude
accounts marked BOT, require numeric ratings, both sides to have moved
and a normal, time-forfeit or insufficient-material ending. This retains
**13,265** games, including 744 draws.

In the 2,555 games with gaps of 75–124, the favorite won 1,443, drew 147
and lost 965. That gives **5.75% draws, 59.93% of decisive games won and
59.35% of all points** before adjustment. The prefix is a convenience
sample and can overrepresent a time zone, tournament or group of players.
[Lichess uses Glicko-2](https://lichess.org/page/rating-systems). A
100-point online gap has no assumed conversion to FIDE Elo. The platforms
also have different time controls and player pools.

## Reproduce or extend the study

The two gzip CSVs contain one row per game. `month` comes from the PGN
date for broadcasts and the archive for online games. `broadcast` is a
local group number assigned by broadcast name, blank for online games.
The remaining columns are `white_rating`, `black_rating` and `white_score`.
Names, player IDs, usernames and moves are omitted.

```sh
python3 compare.py --resamples 2000
python3 compare.py --min-gap 50 --max-gap 149
python3 compare.py --year 2026
python3 compare.py --source online
python3 forecast.py
python3 analyze.py --years 2016 2023 --min-rating 2600 --gap 75 124
python3 analyze.py --years 2024 2026 --min-rating 2600 --gap 75 124
```

`compare.py` prints raw rates first. The adjusted table only includes
bands with both colors at every requested integer gap. Equal ratings are
excluded in comparisons of favorites. Forecasts include ties in rating.

### Optional raw rebuild

The [manifest](data/archives.csv) lists the exact input files, sizes and
SHA-256 digests. The 35 compressed tournament exports and 36 FIDE lists
total about 1.02 GB. The online input is the first 768 MiB of the
[November file](https://database.lichess.org/standard/lichess_db_standard_rated_2026-11.pgn.zst).
Only the first two million records are read. The extractor verifies
checksums, detects incomplete prefixes and caches files under
`data/raw/`. Remove `--download` to require an existing cache. The rebuild
requires the Python package `zstandard` in addition to the standard library.

```sh
uv run --with zstandard==0.23.0 python extract_lichess.py broadcasts --download
uv run --with zstandard==0.23.0 python extract_lichess.py online --download
python3 -m unittest -v
```

[Lichess broadcasts](https://database.lichess.org/#broadcasts) are by
Lichess and its contributors. The filtered broadcast dataset, comparison
figure and broadcast analysis here are adaptations under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Changes include filtering, checking against FIDE, removing identifiers
and computing statistics. Lichess releases its standard online game export
under [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
