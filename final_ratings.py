"""Replay the session once, then use the last ratings to rescore its games."""

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from statistics import mean
from typing import NamedTuple

from counterfactual import as_of, event_expectations, event_rating, expected_percent
from forecast import draw_curve
from top20 import (
    FIDE_START,
    FIRST,
    LAST,
    Result,
    events_for,
    paths,
    period_games,
    players,
    rating_lists,
    results,
)


class Scenarios(NamedTuple):
    """Common order for ratings and for expected scores in hundredths."""

    event_published: int
    event_simulated: int
    final_published: int
    final_simulated: int


@dataclass(frozen=True)
class RescoredGame:
    player: int
    game: Result
    ratings: Scenarios
    opponents: Scenarios
    estimates: Scenarios

    def errors(self):
        actual = int(100 * self.game.score)
        return [(p - actual) ** 2 for p in self.estimates]


def rescore(sample, lists, start, end, weight=0, *, peers=False):
    """Freeze the endpoint without changing the path that produced it.

    Peers mode substitutes each opponent's own path in the scoring pass.
    Keep both perspectives here so each player's record can be checked.
    """
    selected = period_games(sample, start, end)
    histories = paths(selected, lists, start, weight)
    final = {pid: as_of(h, end) for pid, h in histories.items()}
    for pid, games in selected.items():
        for event in events_for(games):
            first = event[0]
            ratings = Scenarios(
                first.opening_rating,
                event_rating(histories[pid], first, start),
                lists[pid][end],
                final[pid],
            )
            if peers:
                for g in event:
                    if not g.peer:
                        continue
                    other_sim = (
                        as_of(histories[g.peer], g.start)
                        if g.start >= start
                        else g.opponent_rating
                    )
                    opponents = Scenarios(
                        g.opponent_rating, other_sim, lists[g.peer][end], final[g.peer]
                    )
                    estimates = Scenarios(
                        *(
                            expected_percent(r - o)
                            for r, o in zip(ratings, opponents, strict=True)
                        )
                    )
                    yield RescoredGame(pid, g, ratings, opponents, estimates)
            else:
                # Score every game, including the draws omitted during the replay.
                # Apply each event's cap rule before selecting any outcome subset.
                values = [event_expectations(event, r) for r in ratings]
                for g, row in zip(event, zip(*values, strict=True), strict=True):
                    if row[0] != g.expected:
                        raise ValueError(
                            f"Unexpected opening score for {pid} in {g.event}"
                        )
                    yield RescoredGame(
                        pid,
                        g,
                        ratings,
                        Scenarios(*([g.opponent_rating] * 4)),
                        Scenarios(*row),
                    )


def draw_models(sample, lists, weight, peers):
    """Estimate the gap-to-draw curves once on the reference replay's opening gaps."""
    training = [
        r
        for r in rescore(sample, lists, FIDE_START, "2026-01-01", weight, peers=peers)
        if not peers or r.game.color == "white"
    ]
    return [
        draw_curve(
            ((r.ratings[i] - r.opponents[i]) / 100, r.game.score) for r in training
        )
        for i in (0, 1)
    ]


def draw_probabilities(r, curves):
    # Keep the same curve when substituting the endpoint for the event rating.
    return [
        curves[i % 2](abs(elo - other) / 100)
        for i, (elo, other) in enumerate(zip(r.ratings, r.opponents, strict=True))
    ]


def summarize(rows, curves=None):
    """Aggregate point totals and squared errors without rounding individual losses."""
    if not rows:
        raise ValueError("No games to score")
    n = len(rows)
    result = {
        "games": n,
        "draws": sum(r.game.score == 0.5 for r in rows),
        "points": sum(r.game.score for r in rows),
    }
    errors = [r.errors() for r in rows]
    for i, name in enumerate(Scenarios._fields):
        result[name + "_points"] = sum(r.estimates[i] for r in rows) / 100
        result[name + "_mse"] = sum(v[i] for v in errors) / (10000 * n)
    if curves is not None:
        probabilities = [draw_probabilities(r, curves) for r in rows]
        for i, name in enumerate(Scenarios._fields):
            result[name + "_draws"] = sum(p[i] for p in probabilities)
            result[name + "_brier"] = mean(
                (p[i] - (r.game.score == 0.5)) ** 2
                for r, p in zip(rows, probabilities, strict=True)
            )
    return result


def summaries(rows, roster, peers=False, curves=None):
    """Pooled peer scores use White's side once. Individual totals use the player's side."""
    grouped = defaultdict(list)
    for r in rows:
        if not peers or r.game.color == "white":
            grouped[None].append(r)
        grouped[r.player].append(r)
    for pid in [None, *roster]:
        group = grouped[pid]
        if not group:
            continue
        for target, subset in (
            ("all", group),
            ("draws", [r for r in group if r.game.score == 0.5]),
            ("decisive", [r for r in group if r.game.score != 0.5]),
        ):
            if subset:
                yield dict(
                    player=roster[pid] if pid else "Pooled",
                    fide_id=pid or "",
                    outcome=target,
                    final_published=group[0].ratings.final_published if pid else "",
                    final_simulated=group[0].ratings.final_simulated if pid else "",
                    **summarize(subset, curves),
                )


def game_rows(rows, roster, curves=None):
    for r in rows:
        g = r.game
        values = {
            "fide_id": r.player,
            "player": roster[r.player],
            "period": g.period,
            "event_id": g.event,
            "event_start": g.start,
            "color": g.color,
            "peer_id": g.peer or "",
            "score": g.score,
            "source": "TWIC" if g.twic_game else "FIDE",
        }
        for k, elo, opponent, pct in zip(
            Scenarios._fields, r.ratings, r.opponents, r.estimates, strict=True
        ):
            values[k + "_elo"] = elo
            values[k + "_opponent"] = opponent
            values[k + "_expected"] = f"{pct / 100:.2f}"
        if curves is not None:
            for k, p in zip(
                Scenarios._fields, draw_probabilities(r, curves), strict=True
            ):
                values[k + "_draw_probability"] = f"{p:.10f}"
        yield values


def write_csv(records):
    writer = None
    for row in records:
        if writer is None:
            writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
            writer.writeheader()
        writer.writerow(
            {
                k: f"{v:.8f}" if k.endswith(("_mse", "_brier", "_draws")) else v
                for k, v in row.items()
            }
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default=FIDE_START[:7], help="First list, YYYY-MM")
    parser.add_argument("--through", default=LAST[:7], help="Final list, YYYY-MM")
    parser.add_argument(
        "--since",
        help="Only score rating periods after this list, without resetting the simulation",
    )
    parser.add_argument(
        "--draw-weight",
        type=float,
        default=0,
        help="Weight in the simulation only (default 0)",
    )
    parser.add_argument("--player", help="One player by FIDE ID or part of their name")
    parser.add_argument(
        "--peers",
        action="store_true",
        help="Only top-20 pairings, using both players' ratings",
    )
    export = parser.add_mutually_exclusive_group()
    export.add_argument(
        "--csv",
        action="store_true",
        help="Pooled and per-player results for all outcomes",
    )
    export.add_argument(
        "--games", action="store_true", help="Per-game ratings and expectations as CSV"
    )
    parser.add_argument(
        "--outcome",
        choices=["all", "draws", "decisive"],
        default="all",
        help="Group to show in the text summary",
    )
    parser.add_argument(
        "--draw-check",
        action="store_true",
        help="Also estimate draw probabilities and show draw counts and Brier scores",
    )
    args = parser.parse_args()
    start, end, since = (
        m + "-01" for m in [args.start, args.through, args.since or args.start]
    )
    lists = rating_lists()
    dates = next(iter(lists.values()))
    if (
        not all(t in dates for t in [start, end, since])
        or not FIRST <= start <= since < end <= LAST
    ):
        parser.error(
            f"Use valid lists from {FIRST[:7]} to {LAST[:7]} with start <= since < through"
        )
    if not 0 <= args.draw_weight <= 1:
        parser.error("draw weight must be between 0 and 1")
    roster = {p.fide_id: p.display for p in players()}
    if args.player:
        roster = {
            pid: name
            for pid, name in roster.items()
            if str(pid) == args.player or args.player.casefold() in name.casefold()
        }
        if len(roster) != 1:
            parser.error("select one player by FIDE ID or name")
    sample = results()
    curves = (
        draw_models(sample, lists, args.draw_weight, args.peers)
        if args.draw_check
        else None
    )
    rows = [
        r
        for r in rescore(sample, lists, start, end, args.draw_weight, peers=args.peers)
        if r.game.period > since and r.player in roster
    ]
    if not rows:
        parser.error("no games in this selection")
    if args.games:
        write_csv(
            game_rows(
                (
                    r
                    for r in rows
                    if not args.peers or args.player or r.game.color == "white"
                ),
                roster,
                curves,
            )
        )
        return
    output = [
        r
        for r in summaries(rows, roster, args.peers, curves)
        if not args.player or r["fide_id"]
    ]
    if args.csv:
        write_csv(output)
        return
    print(
        f"Replay from {args.start}, results after {since[:7]} through {args.through}. Draw weight {args.draw_weight:.0%}."
    )
    print(
        "Both sides use their own ratings. Pooled counts use White once."
        if args.peers
        else "Each player faces historical opponents. A game between two roster members contributes to each record."
    )
    if not any(r["outcome"] == args.outcome for r in output):
        parser.error("no games with the requested outcome")
    if args.draw_check:
        print(
            "Draw counts and Brier scores. Curves fit to July 2021 to January 2026 event ratings and held fixed."
        )
        print(
            "Player                    Games   Draws  Final Elo    Expected at final    Event Brier       Final Brier"
        )
        target, metric = "draws", "brier"
    else:
        print("Same-session fit, lower mean squared error is better.")
        print(
            "Player                    Games  Scored  Final Elo    Expected at final     Event MSE         Final MSE"
        )
        target, metric = "points", "mse"
    print(
        "                                         Pub   Sim      Pub     Sim      Pub      Sim       Pub      Sim"
    )
    for r in output:
        if r["outcome"] != args.outcome:
            continue
        print(
            f"{r['player']:24} {r['games']:5} {r[target]:7.1f}  {r['final_published']:>4} {r['final_simulated']:>5} "
            f" {r['final_published_' + target]:8.2f} {r['final_simulated_' + target]:7.2f}  "
            + " ".join(f"{r[name + '_' + metric]:.6f}" for name in Scenarios._fields)
        )


if __name__ == "__main__":
    main()
