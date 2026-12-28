# Published vs simulated Elo for the top 20

[Download tracker and data (ZIP)](https://github.com/actionatadistance/elo-investigation/archive/refs/heads/main.zip) · [Monthly ratings and results](data/top20_history.csv) · [Published histories since 2016](data/top20_lists.csv)

Unzip the download and open `tracker.html` in a browser. Select a player
and month or drag across the chart. The table follows the same date.

- **Ratings** traces the player's published and simulated Elo. For a
  month with games, compare points scored with points expected at the
  historical ratings and open the individual FIDE calculation.
- **Compare gaps** shows the difference between those ratings alongside
  the other 19 players and their median. Click **Gap** to sort the table.
- **Two players** plots the first player's lead over the second on each
  scale. A negative value means the second player leads. The shift shows
  how much the lead changes under the selected draw rule.
- **[Final Elo test](FINAL_ELO.md)** holds the selected month's ratings
  fixed for every game after the start. See expected points, draw
  probabilities and errors for all results, draws or decisions. The download
  includes the ratings and expected score for each selected game.

**Half** gives draws half their usual effect on the rating. **Start replay**
resets everyone to a chosen published list. You can download the monthly
values for one player or the selected pair as a CSV.

The group is fixed to the [December 2026 FIDE Open top 20](https://ratings.fide.com/download/standard_dec26frl.zip).
Each replay uses **all of that player's standard-rated opponents**.
Every player starts at their actual January 2016 rating. The lines cover
132 monthly lists through December 2026, including inactive months.

**The early peer comparison is provisional.** All published ratings come
from FIDE. For 487 early player-months we reconstructed games from
tournament archives. Carlsen has complete FIDE reports. Starting the
tracker in July 2021 or later gives an entirely FIDE-sourced comparison.
[See all 20 charts and ratings using only FIDE reports](FIDE.md).

## Does Carlsen stand out?

Carlsen's simulated rating exceeds his published one by **159 points**
on the December 2026 list. The next largest gaps are Wesley So at **114**
and Fabiano Caruana at **109**. The other 19 players' median is **71**.
Carlsen's gap peaks at **178** in August 2023. His simulated rating itself
peaks earlier at **3,031** in September 2022.

![Simulated minus published Elo for Carlsen, the other 19 and their median](figures/top20-gap.svg)

### Why does Carlsen gain 159 points?

At Carlsen's published ratings, his 287 draws cost him **392.1 Elo**
before rounding. Removing those changes raises his simulated rating.
That in turn raises his expected score in later games. His 194 wins and
31 losses were worth +350.1 in the original reports, but only +115.0
on the new path. The difference offsets **235.1** of the initial gain.
Rounding each monthly update adds another **2.0** to the difference.

```text
+392.1  draws removed at the published ratings
−235.1  wins and losses revalued at the simulated ratings
  +2.0  difference from monthly rounding
------
+159.0  simulated minus published in December 2026
```

Run `python3 top20.py --effects` for all 20. With partial draw weights
the recalculation term includes the remaining fraction of each draw.

## Follow each player's ratings

The chart scales vary by player to show how both lines evolved, including
the players who started as juniors. The numbers above each chart show
the December 2026 ratings and the gap. A flat line can mean the player
had no rated games in that period.

![Published and simulated Elo over time for the December 2026 top 20](figures/top20.svg)

### December 2026 comparison

Players are listed in published order. The draw rate covers the full
window. The last column shows the first month at the no-draw peak.

| Player | Games | Draws | Published | Half weight | Ignore draws | Gap | Peak and month |
|:--|--:|--:|--:|--:|--:|--:|--:|
| [Magnus Carlsen](https://ratings.fide.com/profile/1503014/chart) | 512 | 56.1% | 2,804 | 2,848 | 2,963 | +159 | 3,031 · 2022-09 |
| [Fabiano Caruana](https://ratings.fide.com/profile/2020009/chart) | 812 | 59.5% | 2,792 | 2,823 | 2,901 | +109 | 2,927 · 2020-02 |
| [Hikaru Nakamura](https://ratings.fide.com/profile/2016192/chart) | 460 | 62.4% | 2,792 | 2,820 | 2,887 | +95 | 2,897 · 2025-12 |
| [Javokhir Sindarov](https://ratings.fide.com/profile/14205483/chart) | 845 | 36.8% | 2,782 | 2,796 | 2,826 | +44 | 2,826 · 2026-10 |
| [Wei Yi](https://ratings.fide.com/profile/8603405/chart) | 553 | 54.8% | 2,758 | 2,780 | 2,837 | +79 | 2,837 · 2026-11 |
| [Wesley So](https://ratings.fide.com/profile/5202213/chart) | 646 | 72.3% | 2,757 | 2,781 | 2,871 | +114 | 2,886 · 2026-09 |
| [Alireza Firouzja](https://ratings.fide.com/profile/12573981/chart) | 732 | 39.5% | 2,756 | 2,770 | 2,796 | +40 | 2,824 · 2021-12 |
| [Anish Giri](https://ratings.fide.com/profile/24116068/chart) | 739 | 66.4% | 2,756 | 2,775 | 2,838 | +82 | 2,879 · 2023-12 |
| [Nodirbek Abdusattorov](https://ratings.fide.com/profile/14204118/chart) | 848 | 45.3% | 2,751 | 2,774 | 2,823 | +72 | 2,853 · 2026-10 |
| [R Praggnanandhaa](https://ratings.fide.com/profile/25059530/chart) | 1,025 | 44.8% | 2,751 | 2,769 | 2,811 | +60 | 2,828 · 2026-01 |
| [Vincent Keymer](https://ratings.fide.com/profile/12940690/chart) | 813 | 38.9% | 2,750 | 2,763 | 2,784 | +34 | 2,811 · 2025-12 |
| [Jan-Krzysztof Duda](https://ratings.fide.com/profile/1170546/chart) | 470 | 55.7% | 2,740 | 2,753 | 2,786 | +46 | 2,804 · 2021-12 |
| [Viswanathan Anand](https://ratings.fide.com/profile/5000017/chart) | 289 | 66.8% | 2,739 | 2,757 | 2,795 | +56 | 2,815 · 2019-02 |
| [Leinier Dominguez Perez](https://ratings.fide.com/profile/3503240/chart) | 249 | 62.2% | 2,732 | 2,752 | 2,791 | +59 | 2,816 · 2024-03 |
| [Le Quang Liem](https://ratings.fide.com/profile/12401137/chart) | 364 | 48.1% | 2,731 | 2,755 | 2,814 | +83 | 2,830 · 2024-08 |
| [Ian Nepomniachtchi](https://ratings.fide.com/profile/4168119/chart) | 517 | 58.6% | 2,725 | 2,744 | 2,791 | +66 | 2,832 · 2023-03 |
| [Arjun Erigaisi](https://ratings.fide.com/profile/35009192/chart) | 1,132 | 38.7% | 2,724 | 2,753 | 2,813 | +89 | 2,886 · 2025-01 |
| [Jorden Van Foreest](https://ratings.fide.com/profile/1039784/chart) | 1,114 | 42.0% | 2,722 | 2,734 | 2,764 | +42 | 2,796 · 2026-04 |
| [Levon Aronian](https://ratings.fide.com/profile/13300474/chart) | 634 | 70.0% | 2,720 | 2,736 | 2,799 | +79 | 2,859 · 2022-03 |
| [M. Amin Tabatabaei](https://ratings.fide.com/profile/12521213/chart) | 960 | 38.8% | 2,720 | 2,747 | 2,791 | +71 | 2,804 · 2026-09 |

## How much does the start date matter?

Each row starts over from that month's official rating and ends at the
December 2026 list. The final column is the median of the other 19
players' simulated ratings minus their individual published ratings.

| Starting list | Carlsen simulated | Gap vs 2,804 | Caruana simulated | Gap vs 2,792 | Median gap among Carlsen's peers |
|:--|--:|--:|--:|--:|--:|
| January 2016 | 2,963 | +159 | 2,901 | +109 | +71 |
| January 2017 | 2,952 | +148 | 2,898 | +106 | +71 |
| January 2018 | 2,948 | +144 | 2,894 | +102 | +64 |
| January 2019 | 2,932 | +128 | 2,892 | +100 | +60 |
| January 2020 | 2,915 | +111 | 2,890 | +98 | +54 |
| January 2021 | 2,907 | +103 | 2,889 | +97 | +51 |
| July 2021 | 2,898 | +94 | 2,887 | +95 | +51 |
| January 2022 | 2,887 | +83 | 2,885 | +93 | +52 |
| January 2023 | 2,867 | +63 | 2,878 | +86 | +43 |
| January 2024 | 2,836 | +32 | 2,867 | +75 | +36 |
| January 2025 | 2,829 | +25 | 2,852 | +60 | +27 |
| January 2026 | 2,825 | +21 | 2,836 | +44 | +12 |
| May 2026 | 2,825 | +21 | 2,819 | +27 | +9 |

Carlsen's published lead over Caruana is 12 points on the final list.
Starting the simulation in 2016 widens that lead to **62 points**.
Starting in July 2021 leaves just **11**. Starting in January 2026 puts
**Caruana 11 points ahead**. A large part of the long-run difference
comes from carrying the earlier results forward.

## Which rating predicted later results better?

Here the opponent always keeps their published rating. The
[paired comparison and p-values](SIGNIFICANCE.md) cover the 898 games
where both players have simulated ratings.

For **19 of the 20 players**, using the published rating in the FIDE
table gave smaller errors on game scores than using the no-draw rating.
On decisive games alone, the no-draw rating beat that same benchmark
for **18 of the 20**. The benchmark matters. FIDE's table estimates
points, which include draws. We also learned a separate curve for the
chance of winning a decisive game. With that adjustment and the color
of the pieces, the published rating was more accurate for **19 of 20**
on decisive games too.

The table reports mean squared error on later games. Lower is better
within each row. The last column compares ignoring draws with published
ratings, using each player's own error.

| Target | Conversion from Elo | Published | Half weight | Ignore draws | Players helped by ignoring draws |
|:--|:--|--:|--:|--:|--:|
| Points, 6,030 results | FIDE table | **0.089098** | 0.089483 | 0.092009 | 1 of 20 |
| Points, 6,030 results | Fitted by color | **0.086042** | 0.086559 | 0.087874 | 1 of 20 |
| Winner, 2,675 decisions | FIDE table | 0.182592 | 0.179936 | **0.177395** | 18 of 20 |
| Winner, 2,675 decisions | Fitted by color | **0.155556** | 0.156795 | 0.160022 | 1 of 20 |

For Carlsen, the 182 eligible games yielded **120.5 points** against
124.16 expected with his published ratings and 136.32 using his no-draw
ratings in the same FIDE table. He won **75 of the 91 decisions**.

### How we tested the ratings

1. Split the history near its midpoint. Start the first replay in January
   2016 and use results posted through July 2021 for training. Start the
   second replay from the actual July 2021 ratings and score games through
   December 2026. The training period includes the provisional tournament
   records. All test games come from individual FIDE reports.
2. For each player, use their rating when the tournament began, before
   its results were known. Keep their opponent's published rating.
   All games update the paths. For scoring, exclude tournaments already
   underway at the start of a replay. Keep the same games for all three
   paths, requiring each absolute gap to be at most 400. This avoids
   having to decide which game qualifies for a rating cap in advance.
3. Convert the gap to a prediction with the FIDE table. For the fitted
   alternative use `logistic(a + b × gap / 100)`. Estimate a separate
   intercept and slope for each draw rule, color and target from 6,983
   earlier player results for points and 3,521 decisions for winners.
   Freeze these coefficients for the later games. The ratings themselves
   still update every month.
4. Compare the prediction with the actual score of 1, ½ or 0. For the
   winner rows, score only games where somebody won. The table conversion
   is the same in both rows, while the fitted conversion learns the
   relationship for each target separately.

Each meeting within the roster can contribute two player results.
Repeating both training and testing with only opponents outside the
roster leaves 4,234 test games and 2,063 decisions. The fitted published
rating still has the lowest pooled error for both targets.
See [each player's errors and sample sizes](data/top20_accuracy.csv).

These are retrospective comparisons. We selected the roster using the
final list, and many games share players or events. The counts of players
favoring each method describe this group. They do not measure statistical
significance or establish how a new rating system would change play.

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

We keep each player's historical K factor, apply the relevant 400-point
rule and round the sum of changes once per rating list. Four players
began below 2,400. Their historical K applies even if their simulated
ratings would have crossed a threshold at a different time. An event that began
before the starting list uses the opening rating in the report. Monthly
game counts refer to the list on which results were rated. The first row
of a replay has zero games because those results are already in the
starting rating.

## Checks and sources

The 13,714 player results cover 12,260 distinct games. There are 1,454
meetings within the group. Each contributes a result to both players'
histories. The normal-weight replay reproduces all 2,640 published
ratings, including starting ratings and inactive months.

| Game source | Active player-months | Player results |
|:--|--:|--:|
| Individual FIDE reports | 863 | 8,780 |
| The Week in Chess, matched to FIDE lists | 487 | 4,934 |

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
  result with the opposite color in the opponent's history.
- In the [monthly CSV](data/top20_history.csv), `points` gives wins plus
  half the draws on that list. `expected_points` adds the expected scores
  under the original FIDE rules and ratings before applying K or rounding.
  Both columns stay fixed when you change the weight given to draws. They
  are zero on the starting list and on lists with no new results.
- For games affected by the rating cap, we restore the opponent's
  rating from the event's opening list before reapplying the rule.
  [Name and ID matches](data/top20_ids.csv) resolve ambiguous names
  and spelling differences. Tournament records from
  [The Week in Chess](https://theweekinchess.com/twic) identify the
  participants. For Alberto Prieto we also checked the [2018 Sunway
  Sitges results](https://sunwaychessfestival.com/en/sitges/results/2018_A).
  Ratings come from the FIDE list for that month.
- [Method and rules](data/README.md) describe how the replay deals with
  rating caps, the expected-score table and rounding. A weight of 1
  provides an independent check against the published values.

### How the early tournament records were matched

The [selection](data/twic_selection.csv) gives one-based game numbers in
[Chess Nerd's November 2026 archive of The Week in Chess](https://github.com/ianrastall/chessnerd/releases/download/pgn-downloads-2026-11-09/twic-public-261109.zip).
We grouped games by FIDE ID, event and opening list, removing rapid,
blitz and tiebreak games. We kept unique combinations matching FIDE's
count and monthly change within half a rating point. That agreement is
part of selection. It cannot independently confirm the identity of every
game. An incorrect match could change the simulation even if the ordinary
replay agrees with the official list.

For these rows `twic_game` identifies the record, `event_id` begins with
`TWIC` and `event_start` gives the opening list date. The actual day is
unnecessary for those pre-2022 events. The extractor checks the archive
checksum and player IDs, reads each result and color, and takes both
ratings and the player's K factor from the relevant FIDE list. Expected
scores for these rows are calculated from the table. The monthly CSV's
`game_source` column distinguishes FIDE, TWIC and months without updates.

## Reproduce offline

Use Python 3.10 or newer from the repository root.

```sh
python3 top20.py
python3 top20.py --player Carlsen --history
python3 top20.py --start 2026-06 --through 2026-11 --draw-weight 0.5
python3 top20.py --draw-weight 1
python3 top20.py --effects --player Carlsen
python3 evaluate_top20.py
python3 evaluate_top20.py --csv > data/top20_accuracy.csv
python3 top20.py --history > data/top20_history.csv
python3 build_tracker.py
python3 -m unittest -q
```

To rebuild this provisional version, put the TWIC ZIP linked above in
`data/raw/twic/` and run `python3 fetch_top20.py --supplement --download`.
For a full rebuild from individual FIDE calculations alone, omit
`--supplement`. The importer reuses cached reports in `data/raw/`.
If FIDE limits requests or returns empty pages, let it recover before
resuming. Omit `--download` to use only cached data.
