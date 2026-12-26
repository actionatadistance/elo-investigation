# Carlsen against the December 2026 top 20

Carlsen played **207 standard-rated games** against 16 of the other
19 players on [FIDE's December 2026 Open list](https://ratings.fide.com/download/standard_dec26frl.zip).
He won 52, drew 138 and lost 17 between the January 2016 and December
2026 rating lists.

He won **75.4% of the 69 decisive games** and scored **58.5% of the
available points**. FIDE's pre-game expectations added up to 126.23
points. Carlsen scored 121, or 5.23 below that total.

## Head to head

The record, points and difference are from Carlsen's side. The rating
column is the opponent's December 2026 rating. Expected points use each
player's rating at the time of the event. Players are selected by their
December 2026 rank, even if they were outside the top 20 at the time.

| Rank | Opponent | Rating | Games | W / D / L | Points | Expected | Difference |
|--:|:--|--:|--:|--:|--:|--:|--:|
| 2 | [Fabiano Caruana](https://ratings.fide.com/profile/2020009) | 2792 | 39 | 7 / 31 / 1 | 22.5 | 21.16 | +1.34 |
| 3 | [Hikaru Nakamura](https://ratings.fide.com/profile/2016192) | 2792 | 15 | 2 / 12 / 1 | 8.0 | 8.78 | -0.78 |
| 4 | [Javokhir Sindarov](https://ratings.fide.com/profile/14205483) | 2782 | 0 | — | — | — | — |
| 5 | [Wei Yi](https://ratings.fide.com/profile/8603405) | 2758 | 8 | 2 / 6 / 0 | 5.0 | 5.24 | -0.24 |
| 6 | [Wesley So](https://ratings.fide.com/profile/5202213) | 2757 | 19 | 4 / 13 / 2 | 10.5 | 11.49 | -0.99 |
| 7 | [Alireza Firouzja](https://ratings.fide.com/profile/12573981) | 2756 | 11 | 6 / 4 / 1 | 8.0 | 7.06 | +0.94 |
| 8 | [Anish Giri](https://ratings.fide.com/profile/24116068) | 2756 | 20 | 6 / 13 / 1 | 12.5 | 12.11 | +0.39 |
| 9 | [Nodirbek Abdusattorov](https://ratings.fide.com/profile/14204118) | 2751 | 3 | 0 / 2 / 1 | 1.0 | 1.95 | -0.95 |
| 10 | [R Praggnanandhaa](https://ratings.fide.com/profile/25059530) | 2751 | 8 | 1 / 4 / 3 | 3.0 | 5.44 | -2.44 |
| 11 | [Vincent Keymer](https://ratings.fide.com/profile/12940690) | 2750 | 7 | 4 / 2 / 1 | 5.0 | 4.87 | +0.13 |
| 12 | [Jan-Krzysztof Duda](https://ratings.fide.com/profile/1170546) | 2740 | 8 | 2 / 5 / 1 | 4.5 | 5.17 | -0.67 |
| 13 | [Viswanathan Anand](https://ratings.fide.com/profile/5000017) | 2739 | 15 | 2 / 13 / 0 | 8.5 | 9.14 | -0.64 |
| 14 | [Leinier Domínguez Pérez](https://ratings.fide.com/profile/3503240) | 2732 | 0 | — | — | — | — |
| 15 | [Lê Quang Liêm](https://ratings.fide.com/profile/12401137) | 2731 | 1 | 1 / 0 / 0 | 1.0 | 0.62 | +0.38 |
| 16 | [Ian Nepomniachtchi](https://ratings.fide.com/profile/4168119) | 2725 | 22 | 6 / 15 / 1 | 13.5 | 13.40 | +0.10 |
| 17 | [Arjun Erigaisi](https://ratings.fide.com/profile/35009192) | 2724 | 4 | 2 / 2 / 0 | 3.0 | 2.46 | +0.54 |
| 18 | [Jorden van Foreest](https://ratings.fide.com/profile/1039784) | 2722 | 7 | 2 / 4 / 1 | 4.0 | 5.08 | -1.08 |
| 19 | [Levon Aronian](https://ratings.fide.com/profile/13300474) | 2720 | 20 | 5 / 12 / 3 | 11.0 | 12.26 | -1.26 |
| 20 | [Mohammad Amin Tabatabaei](https://ratings.fide.com/profile/12521213) | 2720 | 0 | — | — | — | — |
| | **All opponents** | | **207** | **52 / 138 / 17** | **121.0** | **126.23** | **−5.23** |

There were 39 games against Caruana and only one against Lê Quang Liêm.
The combined result weights games equally, so frequent opponents have
more influence. A zero means there were no rated meetings in this window.

## How much difference do the last games make?

| Rating lists after January 2016 | Games | W / D / L | Decisive games won | Points | FIDE expected | All-game fit | Decisions only |
|:--|--:|--:|--:|--:|--:|--:|--:|
| Through December 2025 | 192 | 51 / 129 / 12 | 81.0% | 115.5 | 116.93 | 2,842 | 3,010 |
| Through December 2026 | 207 | 52 / 138 / 17 | 75.4% | 121.0 | 126.23 | 2,828 | 2,952 |

These are [constant performance estimates](data/README.md#fitting-one-performance-rating)
against the other members of today's group. The monthly replay uses all
of Carlsen's opponents, including players outside this group. The
latest 15 meetings in 2026 included five losses and one win, a sizable
addition to a sample of 63 decisions through 2025.

See the [roster](data/top20.csv), the [2016–2025 results](data/carlsen.csv),
the [2026 results](data/carlsen_2026.csv) and the
[calculation notes](data/README.md). For example, the following command
checks the Caruana row.

```sh
python3 analyze.py --years 2016 2026 --min-rating 0 --opponent Caruana
```
