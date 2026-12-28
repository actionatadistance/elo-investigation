# Published vs simulated Elo using only FIDE reports

[Monthly CSV](data/top20_fide_history.csv) · [Download the interactive tracker](https://github.com/actionatadistance/elo-investigation/archive/refs/heads/main.zip) · [Longer replay from 2016](RATINGS.md)

**Carlsen finishes at 2,898 simulated and 2,804 published.** That's
a 94-point difference. Caruana gains 95 points under the same rule, so
Carlsen's lead over him changes by just one point, from 12 to 11.
The median increase for the other 19 players is 51 points.

Each player starts at their own July 2021 FIDE standard rating. We
replay every monthly list through December 2026, giving draws no
effect on the rating. The wins and losses stay the same. Each player
faces the opponent's historical rating, including when both players
appear below. The simulations are separate experiments.

We also [tested both players' simulated ratings against the actual game
scores](SIGNIFICANCE.md). The comparison uses all 898 games between
members of this group and counts each game once.
The [final Elo test](FINAL_ELO.md) takes the last rating from each
replay and applies it back to every game in the same period.

![Carlsen’s rating difference and the median difference for his 19 peers since July 2021](figures/fide-gap.svg)

## Follow Carlsen and Caruana

The lead columns subtract Caruana's rating from Carlsen's.

| List | Carlsen published | Carlsen simulated | Caruana published | Caruana simulated | Published lead | Simulated lead |
|:--|--:|--:|--:|--:|--:|--:|
| 2021-07 | 2,847 | 2,847 | 2,806 | 2,806 | +41 | +41 |
| 2021-12 | 2,856 | 2,875 | 2,792 | 2,815 | +64 | +60 |
| 2022-12 | 2,859 | 2,921 | 2,766 | 2,811 | +93 | +110 |
| 2023-12 | 2,830 | 2,920 | 2,794 | 2,853 | +36 | +67 |
| 2024-12 | 2,831 | 2,920 | 2,805 | 2,879 | +26 | +41 |
| 2025-12 | 2,840 | 2,927 | 2,795 | 2,877 | +45 | +50 |
| 2026-12 | 2,804 | 2,898 | 2,792 | 2,887 | +12 | +11 |

Over those 204 games, Carlsen had **92 wins, 95 draws and 17 losses**.
He scored 139.5 game points against 143.92 expected at his published
ratings. His simulated rating peaked at **2,927 in July 2025**. A higher
simulated rating describes the effect of ignoring draws. It cannot tell
us how the games would have ended if players had different incentives.

## Follow all 20 players

The dashed blue line gives the FIDE rating and the green line gives the
simulation. Each chart uses its own vertical scale. To move month by
month, unzip the download, open `tracker.html` and choose **Use only FIDE
reports from Jul 2021**. Select **Two players** to follow any pair.

![Published vs simulated Elo for all 20 players from July 2021 to December 2026](figures/fide.svg)

## December 2026 ratings

The group consists of the [December 2026 FIDE Open top 20](https://ratings.fide.com/download/standard_dec26frl.zip)
in published order. The half-weight column shows what happens if each
draw changes the rating by half its usual amount. The gap compares the
no-draw replay with the published rating.

| Player | Games | July 2021 | Published | Half weight | Ignore draws | Gap |
|:--|--:|--:|--:|--:|--:|--:|
| [Magnus Carlsen](https://ratings.fide.com/profile/1503014/chart) | 204 | 2,847 | 2,804 | 2,839 | 2,898 | +94 |
| [Fabiano Caruana](https://ratings.fide.com/profile/2020009/chart) | 427 | 2,806 | 2,792 | 2,822 | 2,887 | +95 |
| [Hikaru Nakamura](https://ratings.fide.com/profile/2016192/chart) | 158 | 2,736 | 2,792 | 2,814 | 2,849 | +57 |
| [Javokhir Sindarov](https://ratings.fide.com/profile/14205483/chart) | 342 | 2,558 | 2,782 | 2,796 | 2,820 | +38 |
| [Wei Yi](https://ratings.fide.com/profile/8603405/chart) | 196 | 2,725 | 2,758 | 2,776 | 2,803 | +45 |
| [Wesley So](https://ratings.fide.com/profile/5202213/chart) | 317 | 2,772 | 2,757 | 2,779 | 2,837 | +80 |
| [Alireza Firouzja](https://ratings.fide.com/profile/12573981/chart) | 245 | 2,759 | 2,756 | 2,769 | 2,793 | +37 |
| [Anish Giri](https://ratings.fide.com/profile/24116068/chart) | 349 | 2,776 | 2,756 | 2,774 | 2,820 | +64 |
| [Nodirbek Abdusattorov](https://ratings.fide.com/profile/14204118/chart) | 437 | 2,634 | 2,751 | 2,774 | 2,819 | +68 |
| [R Praggnanandhaa](https://ratings.fide.com/profile/25059530/chart) | 505 | 2,608 | 2,751 | 2,769 | 2,811 | +60 |
| [Vincent Keymer](https://ratings.fide.com/profile/12940690/chart) | 432 | 2,591 | 2,750 | 2,763 | 2,786 | +36 |
| [Jan-Krzysztof Duda](https://ratings.fide.com/profile/1170546/chart) | 178 | 2,738 | 2,740 | 2,751 | 2,766 | +26 |
| [Viswanathan Anand](https://ratings.fide.com/profile/5000017/chart) | 37 | 2,753 | 2,739 | 2,752 | 2,766 | +27 |
| [Leinier Dominguez Perez](https://ratings.fide.com/profile/3503240/chart) | 152 | 2,758 | 2,732 | 2,747 | 2,773 | +41 |
| [Le Quang Liem](https://ratings.fide.com/profile/12401137/chart) | 90 | 2,709 | 2,731 | 2,742 | 2,755 | +24 |
| [Ian Nepomniachtchi](https://ratings.fide.com/profile/4168119/chart) | 240 | 2,792 | 2,725 | 2,743 | 2,776 | +51 |
| [Arjun Erigaisi](https://ratings.fide.com/profile/35009192/chart) | 610 | 2,567 | 2,724 | 2,753 | 2,812 | +88 |
| [Jorden Van Foreest](https://ratings.fide.com/profile/1039784/chart) | 556 | 2,688 | 2,722 | 2,734 | 2,764 | +42 |
| [Levon Aronian](https://ratings.fide.com/profile/13300474/chart) | 290 | 2,782 | 2,720 | 2,734 | 2,776 | +56 |
| [M. Amin Tabatabaei](https://ratings.fide.com/profile/12521213/chart) | 500 | 2,613 | 2,720 | 2,747 | 2,790 | +70 |

## What was checked

July 2021 is the earliest starting list after which every player's games
are covered by individual FIDE calculation reports in this dataset.
Results already counted in that list are part of the starting ratings.
No reconstructed tournament records enter this replay.

- The 654 active monthly reports contain 6,265 player results from
  5,367 distinct games. The 898 meetings between members of the group
  each contribute two results with opposite colors and complementary scores.
- Replaying the normal draw rule reproduces **all 1,320 published
  ratings** across 66 monthly lists for 20 players. This count includes
  starting ratings and months without new games.
- The [monthly CSV](data/top20_fide_history.csv) gives the official and
  simulated ratings, wins, draws, losses, points and expected points.
  Each player's name above links to their FIDE history. For a game-level
  check, see [Carlsen's December 2026 calculations](https://ratings.fide.com/calculations.phtml?id_number=1503014&period=2026-12-01&rating=0).

The [method and start-date comparison](RATINGS.md#how-much-does-the-start-date-matter)
explain how the earlier results affect the ending ratings. The longer
2016 comparison includes reconstructed games for some of Carlsen's peers.

## Reproduce offline

These commands use the game records in the repository and Python 3.10 or newer.

```sh
python3 top20.py --start 2021-07
python3 top20.py --start 2021-07 --draw-weight 0.5
python3 top20.py --start 2021-07 --draw-weight 1
python3 top20.py --start 2021-07 --history > data/top20_fide_history.csv
python3 build_tracker.py
python3 -m unittest -q
```
