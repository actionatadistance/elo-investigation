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
rating on the **May 2026** list and follows seven monthly updates through
December. A flat line can mean the player had no rated games in a month.

![Published and simulated Elo over time for the December 2026 top 20](figures/top20.svg)

In this window Carlsen goes from 2,840 to **2,804 published** and **2,825
simulated**. Caruana goes from 2,788 to **2,792** and **2,819**. The gap
between them narrows from 12 points on the actual December list to 6 in the
two independent replays.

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

The 758 player results come from 77 individual FIDE standard calculations.
There are 168 meetings within the group. Each contributes a result to
both players' histories, leaving 590 distinct games. The normal-weight
replay reproduces all 160 published values in the comparison, including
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
