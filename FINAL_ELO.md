# How well does each player's final Elo fit the whole session?

Run the monthly simulation once. Take the player's rating on the final
list and use that same number for every game in the session, including
draws. Repeat with their final published rating so both enjoy the same
hindsight. **No ratings change during this second pass.**

[Download the offline tracker (ZIP)](https://github.com/actionatadistance/elo-investigation/archive/refs/heads/main.zip) · [Results by player](data/final_ratings.csv) · [Calculation](final_ratings.py)

The [same test on 197,442 tournament games](OTHER_SAMPLES.md) compares
two replays on identical schedules. It also shows why the incomplete
broadcast sample changes the verdict for Carlsen.

Open `tracker.html` and select **Final Elo test**. Choose the player,
starting list and end month. Switch between all games, draws and decisive
games without changing either final rating. **Download test games** gives
the scores, ratings and expected points behind the selected comparison.

## Vincent Keymer in 2026

Start the replay at Keymer's January rating of 2,776 and ignore draws
when updating his rating. He finishes at 2,763 simulated and 2,750
published on the December list. In 79 games he scored **41 points**
with 19 wins, 44 draws and 16 losses. Keep each opponent's original
event rating.

| Keymer rating used | Expected points | Expected minus actual | Mean squared error |
|:--|--:|--:|--:|
| Final published, 2,750 every game | **41.77** | +0.77 | **0.104809** |
| Final simulated, 2,763 every game | 43.17 | +2.17 | 0.105925 |
| Published at each event | 43.52 | +2.52 | 0.106592 |
| Simulated at each event | 44.13 | +3.13 | 0.107004 |

Final simulated Elo beats the changing published rating here. Freezing
the published rating too gives the closest fit. The replay start also
matters. Keep the simulation running from July 2021 and Keymer finishes
at 2,786. Applying that number to the same 79 games gives 45.61 expected
points.

## All opponents

Each player starts at their published rating on the first list. We score
every result reported after that list through December 2026. This view
counts one result per player, so a game between two roster members
appears in each player's record. Each opponent keeps the rating used at
the event. Lower mean squared error (MSE) means a closer fit to individual
game scores.

| Replay start | Player results | Event published | Event simulated | Final published | Final simulated | Players favoring final published / simulated / tied |
|:--|--:|--:|--:|--:|--:|--:|
| January 2026 | 1,036 | 0.096220 | 0.096891 | **0.094068** | 0.094819 | 12 / 6 / 2 |
| July 2021 | 6,265 | 0.087264 | 0.090103 | **0.086851** | 0.093431 | 19 / 1 / 0 |
| January 2016 | 13,714 | **0.090461** | 0.094758 | 0.100638 | 0.111112 | 19 / 1 / 0 |

The July 2021 replay uses [FIDE reports throughout](FIDE.md). Lê Quang
Liêm was the one player whose final simulated rating fit better overall.
The [longer replay](RATINGS.md) includes provisional tournament records
for 487 early player-months. For Magnus Carlsen, whose reports are
complete, the 2016 replay gives **2,963** simulated. Using it throughout
his 512 games gives 405.70 expected points. He scored **337.5**. Using
his final published 2,804 gives 313.71, and his changing published
ratings give 341.70.

### Where do the errors come from?

Here we split the same July 2021 replay by outcome. We keep the same
two endpoints for all three rows.

| Results | Count | Final published MSE | Final simulated MSE | Lower error by player |
|:--|--:|--:|--:|:--|
| All | 6,265 | **0.086851** | 0.093431 | Published for 19 of 20 |
| Draws | 3,376 | **0.018815** | 0.036194 | Published for 20 of 20 |
| Decisive | 2,889 | 0.166355 | **0.160317** | Simulated for 20 of 20 |

The simulation uses the decisive results to update each rating. Its
higher final ratings fit those games better, but overestimate the score
on draws. A drawn game rewards whichever estimate is closer to half a
point. The split uses the realized outcome, which is unknown before play.

## Freeze both players

In **Top 20 only**, keep the same endpoints from the full schedules.
For a given game, use both players' final published ratings or both
final simulated ratings. Each of the 898 meetings in the July 2021 replay
counts once in the pooled comparison.

| Results | Count | Event published | Event simulated | Final published | Final simulated |
|:--|--:|--:|--:|--:|--:|
| All | 898 | 0.085117 | 0.087455 | **0.083494** | 0.084835 |
| Draws | 592 | 0.004679 | 0.007580 | **0.002496** | 0.006376 |
| Decisive | 306 | 0.240736 | 0.241986 | 0.240198 | **0.236625** |

On all meetings the final published rating pair has **1.58% lower MSE**
than the final simulated pair. Much of the simulated increase is shared
by the two players, so the difference between their ratings changes less.

## What about predicting a draw itself?

Choose **Draw probability** to score 1 for a draw and 0 for either side
winning. Expected draws sum the fitted probabilities. Brier scores
average the squared errors per game. The probabilities come from
separate logistic curves for published and simulated rating gaps.
We keep each curve fixed when replacing the opening ratings with the
final ratings. Two identical ratings on different scales can therefore
give slightly different draw estimates.

| Replay and scoring group | Actual draws | Expected with final FIDE | Expected with final sim | FIDE Brier | Sim Brier |
|:--|--:|--:|--:|--:|--:|
| Keymer, January 2026 reset, all opponents | 44 / 79 | 50.61 | 51.77 | 0.244920 | 0.246128 |
| July 2021 replay, all opponents | 3,376 / 6,265 | 3,276.28 | 3,065.25 | 0.223138 | 0.227111 |
| July 2021 replay, both sides in the top 20 | 592 / 898 | 615.79 | 611.99 | 0.225720 | 0.226298 |
| Same replay, only the 2026 top-20 meetings | 139 / 226 | 155.70 | 154.83 | 0.242685 | 0.242729 |

The [top-20 curves](DRAWS.md#what-about-the-top-20) use 672 earlier
meetings. For all opponents, the corresponding curves use 5,229 player
results. Each model uses the absolute opening gap from the July 2021
replay through the January 2026 rating list, with the selected draw
weight. These reference curves stay the same even when you change the
session dates. This can involve scoring the very games used to learn
the curves. Even the final ratings for the last row include 2026 results.

## How to interpret the test

This is a **retrospective fit**. The final ratings incorporate results
from the games being scored. The comparison describes how well one
number summarizes a session. For a test using only information available
at tournament opening, see the [pre-event comparison](SIGNIFICANCE.md).

We obtain expected points from the same [FIDE table](https://handbook.fide.com/chapter/B022024)
as the replay. The all-opponents test reapplies each event's rating
gap rule to the full event before filtering outcomes. The paired test
uses the raw gap to keep the two players' expectations complementary.
For every game we square expected points minus actual points (1, ½ or 0),
then average over the chosen games. A small error in total points can
hide large misses that cancel out.

## Reproduce offline

```sh
python3 final_ratings.py --start 2026-01 --player Keymer
python3 final_ratings.py --start 2021-07 --since 2026-01 --player Keymer
python3 final_ratings.py --draw-check --csv > data/final_ratings.csv
python3 final_ratings.py --peers
python3 final_ratings.py --peers --outcome decisive
python3 final_ratings.py --draw-check
python3 final_ratings.py --draw-check --peers --since 2026-01
python3 final_ratings.py --start 2016-01 --player Carlsen --games
python3 final_ratings.py --start 2022-01 --through 2025-12 --draw-weight 0.5
python3 -m unittest -q
```

The default replay starts in July 2021 with zero draw weight. With
`--peers`, pooled totals and game exports use White's perspective once
per game. Select a player to see that player's perspective instead.
