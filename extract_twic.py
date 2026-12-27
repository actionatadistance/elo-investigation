"""Rebuild the selected early results from The Week in Chess and FIDE lists."""

import hashlib
import re
from collections import Counter, defaultdict
from zipfile import ZipFile

from counterfactual import DATA, expected_percent, rows
from fetch_top20 import archive
from top20 import players

ZIP = DATA / "raw" / "twic" / "twic-public-261109.zip"
SHA256 = "bb315d6470736c52323477cb97efedd4e67a426aebd481eeb7fee4e20134c693"
SCORES = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}


def selected():
    """PGN numbers are one-based in the dated archive, which has one PGN."""
    games = defaultdict(list)
    for row in rows("twic_selection.csv"):
        for number in row["pgn_games"].split():
            games[int(number)].append(row)
    return dict(games)


def headers(selection, path=ZIP):
    """Yield only game headers. Never parse or distribute the moves."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while block := file.read(2**22):
            digest.update(block)
    if digest.hexdigest() != SHA256:
        raise ValueError(f"Unexpected TWIC archive {path}")
    last = max(selection)
    index = 0
    with ZipFile(path) as z, z.open("twic_collection.pgn") as file:
        carry = b""
        while chunk := file.read(2**22):
            blocks = (carry + chunk).split(b'\n[Event "')
            carry = blocks.pop()
            for block in blocks:
                index += 1
                if index not in selection:
                    continue
                if not block.startswith(b'[Event "'):
                    block = b'[Event "' + block
                header = block.replace(b"\r", b"").partition(b"\n\n")[0]
                yield (
                    index,
                    {
                        k.decode(): v.decode("utf-8", errors="replace")
                        for k, v in re.findall(
                            rb'^\[(\w+) "(.*)"\]$', header, re.MULTILINE
                        )
                    },
                )
                if index == last:
                    return
    raise ValueError("Missing games in the TWIC archive")


def opening_lists(needed, download=False):
    """Read the standard rating and K factor in force when the event opened."""
    ratings = {}
    for month, ids in sorted(needed.items()):
        source = archive(month, download)
        names = {str(pid).encode() for pid in ids}
        with ZipFile(source) as z, z.open(z.namelist()[0]) as file:
            header = next(file)
            r = header.index(source.name[9:14].upper().encode())
            k = header.index(b"K ")
            for line in file:
                if line[:15].strip() in names:
                    ratings[month, int(line[:15])] = (
                        int(line[r : r + 5]),
                        int(line[k : k + 3]),
                    )
    return ratings


def extract(download=False):
    """Read the frozen selection and derive the same input fields as FIDE."""
    selection = selected()
    roster = {p.fide_id for p in players()}
    needed = defaultdict(set)
    games = []
    seen = set()
    for index, tags in headers(selection):
        white, black = int(tags["WhiteFideId"]), int(tags["BlackFideId"])
        for row in selection[index]:
            pid = int(row["fide_id"])
            period = row["period"]
            month = row["opening_month"]
            date = tags["Date"][:7].replace(".", "-")
            if (
                pid not in roster
                or pid not in (white, black)
                or (pid, index) in seen
                or tags["Event"] != row["event"]
                or not month <= date < period[:7] < "2022-01"
            ):
                raise ValueError(f"Check PGN game {index} for {pid}")
            seen.add((pid, index))
            needed[month].update([white, black])
            opponent = black if pid == white else white
            score = SCORES[tags["Result"]]
            games.append(
                (
                    row,
                    index,
                    pid,
                    opponent,
                    pid == white,
                    score if pid == white else 1 - score,
                )
            )
    ratings = opening_lists(needed, download)
    for row, index, pid, opponent, white, score in games:
        month = row["opening_month"]
        rating, k = ratings[month, pid]
        opponent_rating = ratings[month, opponent][0]
        if min(rating, k, opponent_rating) <= 0:
            raise ValueError(f"Missing rating or K for game {index}")
        # The selected months precede the one-cap-per-event rule.
        gap = min(400, max(-400, rating - opponent_rating))
        used = rating - gap
        yield {
            "fide_id": pid,
            "period": row["period"],
            "event_id": "TWIC " + row["event"] + " " + month,
            "event_start": month + "-01",
            "rating": rating,
            "k": k,
            "peer_id": opponent if opponent in roster else "",
            "opponent_rating": opponent_rating,
            "opponent_rating_used": used,
            "archive_id": opponent if used != opponent_rating else "",
            "color": "white" if white else "black",
            "score": f"{score:.2f}",
            "expected_pct": expected_percent(gap),
            "twic_game": index,
        }


def validate(records):
    """Check complete counts and one-step changes against the independent lists."""
    from decimal import Decimal

    from counterfactual import as_of, rounded_change
    from top20 import rating_lists

    charts = rating_lists()
    counts = Counter()
    errors = Counter()
    expected = {
        (int(r["fide_id"]), r["period"]): int(r["games"])
        for r in rows("top20_lists.csv")
    }
    for g in records:
        key = g["fide_id"], g["period"]
        counts[key] += 1
        errors[key] += (int(Decimal(g["score"]) * 100) - g["expected_pct"]) * g["k"]
    for (pid, t), count in counts.items():
        prior = as_of(charts[pid], t[:7] + "-00")
        delta = rounded_change(t, Decimal(errors[pid, t]) / 100)
        if count != expected[pid, t] or prior + delta != charts[pid][t]:
            raise ValueError(f"Recheck {pid} on list {t}")
    return counts


if __name__ == "__main__":
    records = list(extract())
    counts = validate(records)
    print(
        f"Verified {len(records):,} player results across {len(counts):,} monthly calculations"
    )
