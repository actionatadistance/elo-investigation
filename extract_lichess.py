"""Filter Lichess monthly PGN exports and verify tournament ratings against FIDE."""

import argparse
import csv
import gzip
import hashlib
import io
import re
import shutil
import sys
import time
from collections import Counter
from datetime import date, timedelta
from urllib.request import Request, urlopen
from zipfile import ZipFile

from counterfactual import DATA, rows

RAW = DATA / "raw"
SCORE = {b"1-0": 1, b"1/2-1/2": 0.5, b"0-1": 0}
CLOCK = re.compile(rb"\[%clk (\d+):([0-5]\d):([0-5]\d)\]")
ANNOTATION = re.compile(rb"\{[^}]*\}|\d+\.{1,3}|[!?]")
TAGS = {
    s.encode()
    for s in [
        "Event",
        "Date",
        "UTCDate",
        "UTCTime",
        "Result",
        "Variant",
        "SetUp",
        "FEN",
        "WhiteElo",
        "BlackElo",
        "White",
        "Black",
        "WhiteRatingDiff",
        "BlackRatingDiff",
        "WhiteFideId",
        "BlackFideId",
        "WhiteTitle",
        "BlackTitle",
        "TimeControl",
        "BroadcastName",
        "Termination",
    ]
}


def source_url(record):
    name = record["file"]
    if record["source"] == "fide":
        return f"https://ratings.fide.com/download/{name}"
    if record["source"] == "broadcasts":
        return f"https://database.lichess.org/broadcast/{name}"
    return f"https://database.lichess.org/standard/lichess_db_standard_rated_{record['month']}.pgn.zst"


def verify(path, record):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    if (
        path.stat().st_size != int(record["bytes"])
        or digest.hexdigest() != record["sha256"]
    ):
        raise ValueError(f"Size or checksum mismatch for {path.name}")


def prepare(record, download):
    """Verify cached bytes. Network access is opt-in."""
    path = RAW / record["source"] / record["file"]
    if path.exists():
        verify(path, record)
        return
    if not download:
        raise FileNotFoundError(
            f"{path} missing. Use --download to populate the cache."
        )
    print(f"Downloading {path.name}", file=sys.stderr)
    path.parent.mkdir(parents=True, exist_ok=True)
    headers = {
        "User-Agent": "elo-investigation (github.com/actionatadistance/elo-investigation)"
    }
    if record["source"] == "online":
        headers["Range"] = f"bytes=0-{int(record['bytes']) - 1}"
    request = Request(source_url(record), headers=headers)
    temp = path.with_suffix(path.suffix + ".tmp")
    time.sleep(1)
    with urlopen(request, timeout=120) as r, temp.open("wb") as f:
        if "Range" in headers and r.status != 206:
            raise ValueError("Server did not honor the partial download request")
        shutil.copyfileobj(r, f)
    verify(temp, record)
    temp.replace(path)


def games(lines, *, online=False, limit=None):
    """Read the Lichess export format. Skip parsing unrelated online games."""
    seen = 0
    selected = False
    tags, moves = {}, b""
    for line in lines:
        if line.startswith(b'[Event "'):
            # Some broadcast headers contain two consecutive Event tags.
            if selected and len(tags) == 1 and b"Event" in tags:
                continue
            if selected:
                yield seen, tags, moves
            if seen == limit:
                return
            seen += 1
            selected = not online or line.startswith(b'[Event "Rated Classical ')
            if selected:
                tags = {}
                moves = b""
        if not selected:
            continue
        if line.startswith(b"["):
            key, _, value = line[1:].partition(b' "')
            if key in TAGS:
                tags[key] = value.rstrip()[:-2]
        elif line.startswith(b"1. "):
            moves = line.strip()
    if limit is not None:
        raise ValueError(f"Need the header after game {limit}, only read {seen}")
    if selected:
        yield seen, tags, moves


def archive_games(record):
    import zstandard

    path = RAW / record["source"] / record["file"]
    online = record["source"] == "online"
    count = int(record["games"])
    with (
        path.open("rb") as stream,
        zstandard.ZstdDecompressor().stream_reader(stream) as reader,
        io.BufferedReader(reader) as buffered,
    ):
        number = 0
        for number, tags, moves in games(
            buffered, online=online, limit=count if online else None
        ):
            yield tags, moves
        if not online and number != count:
            raise ValueError(f"{path.name} should contain {count} games, read {number}")


def long_clocks(moves):
    first = moves.partition(b" 2. ")[0]
    white, separator, black = first.partition(b" 1... ")
    if (
        not separator
        or len(CLOCK.findall(white)) != 1
        or len(CLOCK.findall(black)) != 1
    ):
        return False
    clocks = CLOCK.findall(first)
    return all(
        75 * 60 <= int(h) * 3600 + int(m) * 60 + int(s) <= 3 * 3600
        for h, m, s in clocks
    )


def fide_ratings(path):
    """Read only the ID and standard rating columns of the FIDE text archive."""
    with ZipFile(path) as z, z.open(z.namelist()[0]) as f:
        header = next(f)
        if (
            not header.startswith(b"ID Number")
            or header[113:118].lower() != path.name[9:14].encode()
        ):
            raise ValueError(f"Unexpected FIDE header in {path.name}")
        return {
            int(line[:15]): int(line[113:118])
            for line in f
            if line[113:118].strip().isdigit() and int(line[113:118]) >= 2000
        }


def date_key(g):
    for tag in (b"UTCDate", b"Date"):
        try:
            return date.fromisoformat(g[tag].decode("ascii").replace(".", "-"))
        except (ValueError, KeyError):
            continue


def numbers(g, field):
    values = [g.get(c + field, b"") for c in (b"White", b"Black")]
    if all(v.isdigit() and len(v) <= 12 for v in values):
        return tuple(map(int, values))


def months(day):
    previous = day.replace(day=1) - timedelta(days=1)
    return day.isoformat()[:7], previous.isoformat()[:7]


def matched_month(played, ratings, ids, elo, allowed):
    for month in months(played):
        if month not in allowed:
            continue
        lookup = ratings.get(month, {})
        if (lookup.get(ids[0]), lookup.get(ids[1])) == elo:
            return month


def signature(moves):
    """Ignore formatting, clock comments, evaluation glyphs and the result."""
    plain = ANNOTATION.sub(b"", moves)
    return hashlib.blake2b(b" ".join(plain.split()[:-1]), digest_size=16).digest()


def broadcast_games(records, counts, *, linked=False):
    ratings = {
        r["month"]: fide_ratings(RAW / "fide" / r["file"])
        for r in records
        if r["source"] == "fide"
    }
    seen = set()
    for r in records:
        if r["source"] != "broadcasts":
            continue
        allowed = months(date.fromisoformat(r["month"] + "-01"))
        for g, moves in archive_games(r):
            counts["raw"] += 1
            if (
                g.get(b"Variant") != b"Standard"
                or b"FEN" in g
                or g.get(b"SetUp") == b"1"
                or g.get(b"Result") not in SCORE
            ):
                continue
            counts["standard_result"] += 1
            ids = numbers(g, b"FideId")
            elo = numbers(g, b"Elo")
            if (
                not ids
                or min(ids) == 0
                or ids[0] == ids[1]
                or not elo
                or min(elo) < 2000
            ):
                continue
            counts["ids_ratings"] += 1
            if not long_clocks(moves):
                continue
            counts["long"] += 1
            played = date_key(g)
            if (
                not played
                or played.year < 2024
                or played.isoformat()[:7] not in allowed
            ):
                continue
            counts["in_range"] += 1
            verified = matched_month(played, ratings, ids, elo, allowed)
            if not verified:
                continue
            counts["verified"] += 1
            key = played, ids, signature(moves)
            if key in seen:
                continue
            seen.add(key)
            counts["unique"] += 1
            row = (
                played.isoformat()[:7],
                g[b"BroadcastName"],
                *elo,
                SCORE[g[b"Result"]],
            )
            yield (row, ids, verified) if linked else row


def online_classical(g):
    tc = re.fullmatch(rb"(\d+)\+(\d+)", g.get(b"TimeControl", b""))
    return tc is not None and int(tc[1]) + 40 * int(tc[2]) >= 1500


def online_games(records, counts, *, linked=False):
    for r in records:
        if r["source"] != "online":
            continue
        counts["raw"] += int(r["games"])
        for g, moves in archive_games(r):
            counts["classical_label"] += 1
            if not online_classical(g) or g.get(b"Result") not in SCORE:
                continue
            counts["classical_result"] += 1
            if b"BOT" in (g.get(b"WhiteTitle"), g.get(b"BlackTitle")):
                continue
            counts["no_bot"] += 1
            elo = numbers(g, b"Elo")
            if not elo or min(elo) <= 0:
                continue
            counts["ratings"] += 1
            # Require both players to have moved, even for a time loss.
            if b" 1... " not in moves or g.get(b"Termination") not in (
                b"Normal",
                b"Time forfeit",
                b"Insufficient material",
            ):
                continue
            counts["played"] += 1
            row = (r["month"], None, *elo, SCORE[g[b"Result"]])
            yield (row, g) if linked else row


def write_csv(path, fields, records):
    """Write a reproducible gzip file without embedding a filename or timestamp."""
    temp = path.with_suffix(".tmp")
    with (
        temp.open("wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed,
        io.TextIOWrapper(compressed, encoding="ascii", newline="") as f,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(records)
    temp.replace(path)


def numbered(row, groups):
    month, label, white, black, score = row
    group = groups.setdefault(label, len(groups) + 1) if label is not None else ""
    return month, group, white, black, score


def write_sample(path, sample):
    """Store scores and ratings only. Number broadcasts by first appearance."""
    groups = {}
    write_csv(
        path,
        ("month", "broadcast", "white_rating", "black_rating", "white_score"),
        (numbered(row, groups) for row in sample),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["broadcasts", "online"])
    parser.add_argument(
        "--download", action="store_true", help="Download absent archives into data/raw"
    )
    args = parser.parse_args()
    sources = {"broadcasts", "fide"} if args.source == "broadcasts" else {"online"}
    records = [r for r in rows("archives.csv") if r["source"] in sources]
    if not records:
        parser.error("Missing archive entries")
    for record in records:
        prepare(record, args.download)
    counts = Counter()
    reader = broadcast_games if args.source == "broadcasts" else online_games
    path = DATA / f"{args.source}.csv.gz"
    write_sample(path, reader(records, counts))
    for step, count in counts.items():
        print(f"{step:20} {count:>10,}")
    print(f"Wrote {path.name}")


if __name__ == "__main__":
    main()
