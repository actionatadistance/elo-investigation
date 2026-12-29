# Carlsen sample

[carlsen.csv](carlsen.csv) and [carlsen_2026.csv](carlsen_2026.csv)
contain one row per game from Magnus Carlsen's
[FIDE standard rating calculations](https://ratings.fide.com/profile/1503014/calculations).
There are 58 events in 2016–2025 and four in 2026. The reports were
retrieved on 26 December 2026. No rapid, blitz or Armageddon results are included.

## Reading the rows

- `period` is the rating list date. Select that month and **Standard** in
  [Carlsen's calculations](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2018-12-01&rating=0)
  to check a row. `event_id` identifies the FIDE event and `event_start` is
  its opening date. The source order need not be chronological within an event.
- `rating` is Carlsen's rating for the calculation. `opponent` is the name
  in the report. `opponent_rating_used` is the rating FIDE used, which can
  differ from the opponent's published rating. `capped=1` preserves FIDE's
  asterisk for a 400-point adjustment. All 11 such rows are below 2700.
- `color` and `score` are from Carlsen's perspective. Separate games can have
  identical rows. For example, the
  [2018 title match](https://old.fide.com/component/content/article/1-fide-news/11286-magnus-carlsen-wins-the-tiebreak-and-holds-the-title-of-the-world-champion.html)
  produced six draws with each color. Keep all twelve.
- `expected` is the pre-game expected score used by FIDE. The report gives
  `chg = score − expected`, so the importer recovers `expected = score − chg`.
  The adjacent `K*chg` column measures rating points and is on a different scale.

The [400-point rule in 2022](https://handbook.fide.com/chapter/B022022)
limited the adjustment to one game per tournament. The
[regulations from March 2024](https://handbook.fide.com/chapter/B022024)
changed it again. Preserving the calculation for each game avoids applying
one rule retrospectively. All 512 expected scores were checked against
table 8.1.2 using the rating differences displayed in the reports.

## Rebuild from FIDE

From the repository root, run `python3 fetch_fide.py`. This optional step
needs network access on the first run. It uses the same public data as the
[FIDE rating chart](https://ratings.fide.com/profile/1503014/chart) and
individual reports. Raw responses are cached in the ignored `data/raw/`
directory. If FIDE returns an empty page, the importer retries. If it stops,
run the same command later to resume. The CSVs are left intact if a report
is missing. Use a fresh checkout to fetch a new copy.

The importer checks 131 monthly lists from February 2016 through December
2026, then reads the 55 periods with standard games. The January 2016 list
covers December 2015 events. The importer checks event dates, game counts,
point totals and the sum of each event's unscaled changes. It also compares
each period's game count with the chart. It writes both game files and
[published.csv](published.csv). The games are split by event year to keep
the original decade available. The committed files allow the analysis to
run even if FIDE changes its site.

## The 2026 extension

The 28 standard games come from the
[June](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2026-06-01&rating=0),
[July](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2026-07-01&rating=0)
and [December](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2026-12-01&rating=0)
calculation reports. All opponents, colors, ratings and results also
match an independent reconstruction from Mark Crowther's *The Week in
Chess* tournament files linked below.
The starting ratings agree with the official
[May](https://ratings.fide.com/download/standard_may26frl.zip) and
[November](https://ratings.fide.com/download/standard_nov26frl.zip) lists.

| List | Event and game source | W / D / L | Points | Expected | Change before rounding | New rating |
|:--|:--|--:|--:|--:|--:|--:|
| June | [TePe Sigeman](https://theweekinchess.com/chessnews/events/31st-tepe-sigeman-co-chess-tournament-2026) | 4 / 2 / 1 | 5 | 4.86 | +1.4 | 2,841 |
| July | [Norway Chess](https://theweekinchess.com/chessnews/events/14th-norway-chess-2026) | 3 / 3 / 4 | 4.5 | 6.28 | −17.8 | 2,823 |
| December | [Total Chess Pilot](https://theweekinchess.com/chessnews/events/total-chess-pilot-2026) | 1 / 9 / 1 | 5.5 | 7.40 | −19.0 | 2,804 |

Only the ten regular games count at
[Norway Chess](https://ratings.fide.com/tournament_src_report.phtml?code=478622).
The event opened in May, so Carlsen's calculation uses 2,840 even though
Sigeman had raised his rating to 2,841 by the time Norway Chess ended.

The Budapest pilot's [fast classical games](https://www.fide.com/martirosyan-defeats-carlsen-on-day-3-in-budapest/)
used 45 minutes plus 30 seconds per move. Include the ten games from
[group C](https://theweekinchess.com/assets/files/pgn/totalchpilotgpc26.pgn)
and the game against Artemiev in [knockout round 2.31](https://theweekinchess.com/assets/files/pgn/totalchpilotko26.pgn).
The other three classical results in the knockout file have either no moves
or just White's first move. Exclude those [forfeits](https://www.fide.com/anish-giri-and-alireza-firouzja-reach-total-chess-final/),
blitz, rapid and tiebreaks. This selection reproduces the December list.
FIDE event IDs are 464445 for Sigeman, 478622 for Norway, 504998 for
the Budapest group and 505880 for the knockout.

## Replaying the lists

[published.csv](published.csv) gives the 55 active lists from the FIDE chart
after the January 2016 start. Months without games carry the last rating
forward. [uncapped.csv](uncapped.csv) restores the published opponent ratings
for the 11 games with asterisks in the individual reports. Each row includes
an opponent ID and the FIDE ratings archive for the event's first month.
Carlsen played Balogun twice in one event. An adjusted opponent rating
would already bake Carlsen's original rating into the replay.

1. Take Carlsen's simulated rating on the opening date of each tournament.
   Keep each opponent's actual rating on that date.
2. Calculate the expected score from [FIDE table 8.1.2](https://handbook.fide.com/chapter/B022024).
   Apply the 400-point cap to each eligible game under the
   [earlier rules](https://handbook.fide.com/chapter/B022017), to the largest
   difference only from [January 2022](https://handbook.fide.com/chapter/B022022)
   through February 2024, and to every eligible game again from March 2024.
   Under the October 2025 amendment players rated at least 2650 have no cap.
   When ignoring draws, remove them before deciding which game gets the cap.
3. Sum `10 × weight × (score − expected)` across all the month's events.
   Wins and losses have weight 1. A draw still scores half a point and only
   its rating change is scaled. Round the monthly change once as described
   below and add it to the previous list rating.

With normal scoring the replay agrees with all 55 active lists and ends
at 2,804. Ignoring draws produces a 2,963 endpoint under either rounding
convention.

## Why the rounding convention changes in 2018

The [July 2018 calculation](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2018-07-01&rating=0)
gives Carlsen exactly −1.50 over eight games. FIDE published 2,842 after
2,843. Rounding the signed change away from zero would give 2,841.

We tested the switch on [30 player-months outside the top 20](rounding_2018.csv).
In both months all nine positive half-point changes rounded up. All six
negative ties on the **August 2018** list rounded toward zero. All six
on the **September 2018** list rounded away from zero. For example,
[2810301 in August](https://ratings.fide.com/calculations.phtml?id_number=2810301&period=2018-08-01&rating=0)
kept 2,429 after −0.50, while
[4900847 in September](https://ratings.fide.com/calculations.phtml?id_number=4900847&period=2018-09-01&rating=0)
fell from 2,571 to 2,570 after −0.50.

The replay follows the behavior in the lists. Through August 2018 it
rounds an exact tie to the higher rating. Starting in September 2018 it
rounds the change away from zero. This is an empirical cutoff for the
calculation, without assuming that a rule was formally amended that month.
The comparison uses exact decimal arithmetic.

To check a row, calculate 10 times the difference between the player's
score and the sum of the expected scores against the listed opponents.
The opening and closing ratings, numbers of games and K factors come
from FIDE's [July](https://ratings.fide.com/download/standard_jul18frl.zip),
[August](https://ratings.fide.com/download/standard_aug18frl.zip) and
[September](https://ratings.fide.com/download/standard_sep18frl.zip) standard
lists. Results come from [The Week in Chess](https://theweekinchess.com/twic)
via [Chess Nerd's November 2026 collection](https://github.com/ianrastall/chessnerd/releases/download/pgn-downloads-2026-11-09/twic-public-261109.zip).
We selected one event per player-month, 5–15 distinct opponents, starting
ratings of at least 2,400 for the player, K=10, gaps up to 400 and a
complete match to the FIDE game count and opening ratings. We excluded
members of the current top 20, online games and events marked rapid,
blitz or tiebreak. The sample contains exact half-point changes before
looking at the direction of rounding. The tests recompute every row.

## Fitting one performance rating

For each opponent rating `r`, the smooth Elo formula gives
`E(R, r) = 1 / (1 + 10 ** ((r − R) / 400))`. Solve for the single `R` at which
the weighted expected points equal the weighted actual points. This fit uses
uncapped ratings and no K factor, table rounding or starting rating. With
zero draw weight it fits the share of wins **conditional on a decisive
result**. No decisive games give no estimate. All wins or all losses give
no finite solution. The resulting number is on a different scale from a
rating for points in all games.

## Other public samples

See the [broader study](../STUDY.md) for data sources, filtering and
reproduction of [broadcasts.csv.gz](broadcasts.csv.gz) and
[online.csv.gz](online.csv.gz). The broadcast sample uses
[Lichess broadcasts](https://database.lichess.org/#broadcasts) by Lichess
and contributors, adapted under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

### Linking repeat players

The [frozen rating study](../OTHER_SAMPLES.md) adds two gzip CSVs to each
original sample. The original five columns and game order are unchanged.

* `broadcasts_links.csv.gz` and `online_links.csv.gz` have one row per game
  in the same order as the corresponding original CSV. `white` and `black`
  are local player numbers, assigned on first appearance from FIDE ID or
  case-insensitive Lichess username. The two number systems are separate.
  `period` gives the matching list month in broadcasts and chronological
  rank by UTC date and time online. The last two columns give each player's
  listed K in the matched month, or the fixed K of 10 for the online proxy.
* `broadcasts_players.csv.gz` and `online_players.csv.gz` use those local
  numbers in `player`. The broadcast file gives the December 2026 and
  January 2026 FIDE standard ratings, summed FIDE game counts for the
  February 2024 through December 2026 lists and, for the 20 roster members,
  their rank in [top20.csv](top20.csv). The online file gives the last
  sampled game's displayed rating plus its signed rating change. If that
  change is missing, the endpoint stays blank. No usernames are stored.
* [sample_ratings.csv](sample_ratings.csv) compares points with all models
  available. `one` freezes the player and uses each historical opponent,
  while `both` freezes both players and counts the game once. Both players
  must meet any filter in paired comparisons. `event` is the baseline using
  the original ratings for that game. `published`, `counting` and
  `ignoring` use final ratings. Player win counts compare published with
  ignoring draws and apply only to the one-player test.
* [sample_shifts.csv](sample_shifts.csv) compares the two replays even if
  a closing FIDE or platform rating is missing. `median_elo_change` measures
  ignoring minus counting draws. Draw counts are by player at the event's
  published ratings. Gaps and errors use games with both players in the group.
* [sample_checks.csv](sample_checks.csv) reports draw probabilities and the
  separate test using only earlier ratings. `draw_brier` uses the absolute
  gap and `level_draw_brier` adds the lower rating's band. `points_mse`
  includes all scores. `drawn_points_mse` and `decisive_points_mse` split
  the same forecasts by outcome. `decisive_winner_error` gives a wrong
  pick 1, a correct pick 0 and equal expected scores 0.5. Positive loss
  differences favor the model compared with ignoring draws. The intervals
  and `p` columns group by broadcast. `player_p` omits one player at a time.
* [broadcasts_top20.csv](broadcasts_top20.csv) compares each original
  roster member's observed and expected points in the tournament sample.

The raw rebuild uses the [original manifest](archives.csv) plus the
[December 2026 standard list](https://ratings.fide.com/download/standard_dec26frl.zip),
whose size and SHA-256 are in [extract_replays.py](../extract_replays.py).
The extractor verifies the raw files and checks every game and group number
against the original CSV before writing links. Omit `--download` to use
only already cached files.

```sh
uv run --with zstandard==0.23.0 python extract_replays.py broadcasts --download
uv run --with zstandard==0.23.0 python extract_replays.py online --download
```

### Rating pool comparison

[pool_replay.csv](pool_replay.csv) compares [joint updates](../POOL_REPLAY.md)
under four rules. Both sides always use the same simulation.

* `listed` uses each player's first observed rating and monthly K. `entry`
  keeps the first K throughout. `constant` uses K = 20 for everyone.
  `equal` also sets every starting rating to 2300. All retain the monthly
  K limit. Elite status always uses the original first rating.
* `training` rescores the 2024–25 sample. `later` is the original 2026
  paired test. `later_2600` restricts both players to 2600+ with at least
  20 earlier games each. `later_wide` removes the published gap cutoff
  and January rating requirement.
* The raw point and winner metrics match [sample_checks.csv](sample_checks.csv).
  `calibrated_points_mse` scores expected points on all games.
  `decisive_win_brier` scores the probability of a White win on decisive
  games. Both calibrated metrics learn separate curves for each pool
  using 2025 outcomes and ratings frozen after 2024.
* Positive `ignoring_minus_counting` values favor counting draws. The
  95% intervals and `broadcast_p` use broadcast groups. `player_p` is
  a delete-one-player jackknife. The training rows omit inference.
