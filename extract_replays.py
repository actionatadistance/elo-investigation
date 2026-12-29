"""Recover repeat players for the two existing Lichess samples, with local keys."""

import argparse
from collections import Counter
from zipfile import ZipFile

from compare import sample
from counterfactual import DATA, rows
from extract_lichess import (
    RAW,
    broadcast_games,
    numbered,
    online_games,
    prepare,
    write_csv,
)

# The original manifest stops with the last list needed to verify PGN openings.
FINAL_LIST = {
    "source": "fide",
    "month": "2026-12",
    "file": "standard_dec26frl.zip",
    "bytes": 13570012,
    "sha256": "ec835c67a53704609da592b0e570fa902ea678df599b8919af9a842f4bbc726c",
}


def local_pair(keys, names):
    white, black = (keys.setdefault(name, len(keys) + 1) for name in names)
    if white == black or not all(names):
        raise ValueError("Need two distinct players")
    return white, black


def checked(source, linked):
    """Refuse to make a positional join if any original row or count changes."""
    labels = {}
    for record, original in zip(linked, sample(source), strict=True):
        month, group, w, b, score = numbered(record[0], labels)
        if (month, group or 0, w, b, score) != original:
            raise ValueError(f"Raw game disagrees with {source}.csv.gz")
        yield record


def player_lists(records, keys):
    """Collect K, endpoints and a rough denominator for schedule coverage."""
    wanted = {str(pid).encode(): key for pid, key in keys.items()}
    ks, final, january = {}, {}, {}
    counts = Counter()
    for r in records:
        if r["source"] != "fide":
            continue
        month = r["month"]
        with ZipFile(RAW / "fide" / r["file"]) as z, z.open(z.namelist()[0]) as f:
            header = next(f)
            if header[113:118].lower() != r["file"][9:14].encode():
                raise ValueError(f"Unexpected rating columns for {month}")
            for line in f:
                key = wanted.get(line[:15].strip())
                if key is None:
                    continue
                rating = int(line[113:118].strip() or 0)
                if month >= "2024-02":
                    counts[key] += int(line[118:123].strip() or 0)
                if rating:
                    ks[month, key] = int(line[123:126].strip() or 0)
                    if month == "2026-01":
                        january[key] = rating
                    if month == FINAL_LIST["month"]:
                        final[key] = rating
    ranks = {keys[int(r["fide_id"])]: int(r["rank"]) for r in rows("top20.csv")}
    players = [
        (p, final.get(p), january.get(p), counts[p], ranks.get(p))
        for p in keys.values()
    ]
    return ks, players


def tournaments(records):
    keys, games = {}, []
    raw = broadcast_games(records, Counter(), linked=True)
    for _, ids, month in checked("broadcasts", raw):
        games.append((month, *local_pair(keys, ids)))
    ks, players = player_lists(records + [FINAL_LIST], keys)
    links = [(m, w, b, ks[m, w], ks[m, b]) for m, w, b in games]
    return links, players


def online(records):
    keys, games = {}, []
    raw = online_games(records, Counter(), linked=True)
    for row, tags in checked("online", raw):
        colors = (b"White", b"Black")
        pair = local_pair(keys, tuple(tags[c].lower() for c in colors))
        when = (tags[b"UTCDate"], tags[b"UTCTime"])
        changes = [tags.get(c + b"RatingDiff") for c in colors]
        post = [
            r + int(d) if d else None for r, d in zip(row[2:4], changes, strict=True)
        ]
        games.append((when, pair, post))

    # Keep the order but omit usernames, timestamps and individual rating changes.
    final = {}
    links = [None] * len(games)
    order = sorted(range(len(games)), key=lambda i: games[i][0])
    for rank, i in enumerate(order, 1):
        _, pair, post = games[i]
        links[i] = (f"{rank:06}", *pair, 10, 10)
        # A missing last change makes the endpoint unknown, even with earlier data.
        final.update(zip(pair, post, strict=True))
    return links, [(p, final[p], None, None, None) for p in keys.values()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["broadcasts", "online"])
    parser.add_argument(
        "--download", action="store_true", help="Fetch missing archives"
    )
    args = parser.parse_args()
    source = args.source
    sources = {"broadcasts", "fide"} if source == "broadcasts" else {"online"}
    records = [r for r in rows("archives.csv") if r["source"] in sources]
    for record in records:
        prepare(record, args.download)
    if source == "broadcasts":
        prepare(FINAL_LIST, args.download)
        links, players = tournaments(records)
    else:
        links, players = online(records)
    write_csv(
        DATA / f"{source}_links.csv.gz",
        ("period", "white", "black", "white_k", "black_k"),
        links,
    )
    write_csv(
        DATA / f"{source}_players.csv.gz",
        ("player", "final", "jan_2026", "listed_games", "roster_rank"),
        players,
    )
    print(
        f"{source} matched {len(links):,} games, {len(players):,} players, "
        f"{sum(p[1] is not None for p in players):,} final ratings"
    )


if __name__ == "__main__":
    main()
