# Published vs simulated Elo for the top 20

[Download tracker and data (ZIP)](https://github.com/actionatadistance/elo-investigation/archive/refs/heads/main.zip) · [Monthly ratings and results](data/top20_history.csv) · [Published histories since 2016](data/top20_lists.csv)

Unzip the download and open `tracker.html` in a browser. Select a player, drag across the
chart or use the month slider. The table shows everyone at that same date.
Select **Gap** to sort by the difference between simulated and published
ratings. **Compare gaps** overlays that difference with all 19 peers and
their monthly median. **Half** gives draws half their usual effect on the
rating. **Start replay** resets everyone to a chosen published list.

The group is fixed to the [December 2026 FIDE Open top 20](https://ratings.fide.com/download/standard_dec26frl.zip).
Each line uses **all of that player's standard-rated opponents**, including
players outside the top 20. The comparison starts with everyone's published
rating on the **July 2021** list and follows 65 monthly updates through
December 2026. A flat line can mean the player had no rated games in a month.

![Published and simulated Elo over time for the December 2026 top 20](figures/top20.svg)

Carlsen's published lead over Caruana is **12 points** on the December
2026 list. In the replay from July 2021, the lead is **11**. Ignoring
draws lifts both players by almost the same amount over this interval.

## How much does the start date matter?

Each row starts over from that month's official rating and ends at the
December 2026 list. The final column is the median of the other 19
players' simulated ratings minus their individual published ratings.

| Starting list | Carlsen simulated | Gap vs 2,804 | Caruana simulated | Gap vs 2,792 | Median gap among Carlsen's peers |
|:--|--:|--:|--:|--:|--:|
| July 2021 | 2,898 | +94 | 2,887 | +95 | +51 |
| January 2022 | 2,887 | +83 | 2,885 | +93 | +52 |
| January 2023 | 2,867 | +63 | 2,878 | +86 | +43 |
| January 2024 | 2,836 | +32 | 2,867 | +75 | +36 |
| January 2025 | 2,829 | +25 | 2,852 | +60 | +27 |
| January 2026 | 2,825 | +21 | 2,836 | +44 | +12 |
| May 2026 | 2,825 | +21 | 2,819 | +27 | +9 |

## How to read the simulations

Each player starts at the same rating in both series. The published line
uses FIDE's standard rating history directly. The simulated line recalculates
the player's expected score for each game from the simulated rating at the
start of the event. Opponents retain their actual ratings. Wins and losses
count normally, while a draw contributes zero to the update by default.

The simulations are independent. If Carlsen plays Caruana, Carlsen's
simulation faces the historical Caruana, and Caruana's simulation faces
the historical Carlsen. Sorting the results shows the size of a change
under the chosen rule. It cannot establish a player's true strength or
predict how players would respond to a rule change.

We keep the K factor in each FIDE report, apply the relevant 400-point
rule and round the sum of changes once per rating list. An event that began
before the starting list uses the opening rating in the report. Monthly
game counts refer to the list on which results were rated. The first row
of a replay has zero games because those results are already in the
starting rating.

## Checks and sources

The 6,265 player results come from 654 individual FIDE standard calculations.
There are 898 meetings within the group. Each contributes a result to
both players' histories, leaving 5,367 distinct games. The normal-weight
replay reproduces all 1,320 published values in the comparison, including
starting ratings and inactive months.

- [Players and FIDE IDs](data/top20.csv) fix the cohort. [Published lists](data/top20_lists.csv)
  give a monthly rating and game count for every player from January 2016.
  The source is each player's FIDE chart, for example
  [Caruana](https://ratings.fide.com/profile/2020009/chart).
  All 2,640 game counts agree with the [monthly archives](https://ratings.fide.com/download.phtml).
  The only rating difference is Erigaisi in June 2018. His
  [chart](https://ratings.fide.com/profile/35009192/chart) gives 2,505 and
  the [archive](https://ratings.fide.com/download/standard_jun18frl.zip) gives
  2,506. We use the chart throughout.
- [Game inputs](data/top20_games.csv.gz) preserve the period, event ID,
  start date, player rating, K, opponent rating, color, result and historical
  expected score in hundredths. Check an event in the player's calculations,
  for example [Caruana in December](https://ratings.fide.com/calculations.phtml?id_number=2020009&period=2026-12-01&rating=0).
  The peer ID links games within the 20. The importer checks for a reverse
  result in the opponent's report.
- For games affected by the rating cap, we restore the opponent's
  rating from the event's opening list before reapplying the rule.
  [Name and ID matches](data/top20_ids.csv) resolve ambiguous names
  and spelling differences. Tournament records from
  [The Week in Chess](https://theweekinchess.com/twic) identify the
  participants. Ratings come from the FIDE list for that month.
- [Method and rules](data/README.md) describe how the replay deals with
  rating caps, the expected-score table and rounding. A weight of 1
  provides an independent check against the published values.

## Reproduce offline

Use Python 3.10 or newer from the repository root.

```sh
python3 top20.py
python3 top20.py --player Carlsen --history
python3 top20.py --start 2026-06 --through 2026-11 --draw-weight 0.5
python3 top20.py --draw-weight 1
python3 top20.py --history > data/top20_history.csv
python3 build_tracker.py
python3 -m unittest -q
```

To rebuild the inputs from FIDE, run `python3 fetch_top20.py --download`.
The importer reuses reports cached under `data/raw/`. If the service
returns empty pages, let it recover before resuming. Omit `--download`
to work entirely from a populated cache.
