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
