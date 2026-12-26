# Carlsen sample

[carlsen.csv](carlsen.csv) contains one row per game from Magnus Carlsen's
[FIDE standard rating calculations](https://ratings.fide.com/profile/1503014/calculations).
The sample covers 58 events in 2016–2025. The source was retrieved on
26 December 2026. No rapid, blitz or Armageddon results are included.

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
one rule retrospectively. The 484 expected scores were checked against
table 8.1.2 using the rating differences displayed in the reports.

## Rebuild from FIDE

From the repository root, run `python3 fetch_fide.py`. This optional step
needs network access on the first run. It uses the same public data as the
[FIDE rating chart](https://ratings.fide.com/profile/1503014/chart) and
individual reports. Raw responses are cached in the ignored `data/raw/`
directory. If FIDE returns an empty page, the importer retries. If it stops,
run the same command later to resume. The CSV is left intact if a report
is missing. Use a fresh checkout to fetch a new copy.

The importer checks all 120 monthly lists from February 2016 through January
2026, then reads the 52 periods with standard games. The January 2016 list
covers December 2015 events and the January 2026 list has no standard games.
The importer checks event dates, game counts, point totals and the sum of
each event's unscaled changes before writing the CSV. It also compares each
period's game count with the chart. FIDE can change its page layout, so the
committed CSV is the input for the published results.

## The 2026 extension

[carlsen_2026.csv](carlsen_2026.csv) adds the 28 standard games on the
June, July and December 2026 lists. It uses game headers from Mark Crowther's
*The Week in Chess*. FIDE's individual reports were unavailable for this
extension. The game counts and new ratings can be checked on
[Carlsen's FIDE chart](https://ratings.fide.com/profile/1503014/chart).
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
`sigeman`, `total-c` and `total-ko` are local labels.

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
   its rating change is scaled. Round the monthly change once, with exact
   half points away from zero. Add this to the previous list rating.

With normal scoring the replay agrees exactly with 49 of the 55 active lists
and ends at 2,804. For [July 2018](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2018-07-01&rating=0)
the eight games give exactly −1.50, so rounding the change gives 2,841 from
2,843. The list says 2,842. The replay stays one point below the list for
six active months, then agrees again in June 2019. The code leaves the
difference visible. A check with binary floating-point sums in report order
moved the final no-draw result by one point. Treat these as estimates.

## Fitting one performance rating

For each opponent rating `r`, the smooth Elo formula gives
`E(R, r) = 1 / (1 + 10 ** ((r − R) / 400))`. Solve for the single `R` at which
the weighted expected points equal the weighted actual points. This fit uses
uncapped ratings and no K factor, table rounding or starting rating. With
zero draw weight it fits the share of wins **conditional on a decisive
result**. No decisive games give no estimate. All wins or all losses give
no finite solution. The resulting number is on a different scale from a
rating for points in all games.
