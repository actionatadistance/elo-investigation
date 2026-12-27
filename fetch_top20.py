"""Rebuild the December 2026 top 20 cohort from FIDE standard calculations."""

import argparse
import csv
import gzip
import io
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from urllib.request import Request, urlopen
from zipfile import ZipFile

from counterfactual import DATA, expected_percent, rows
from fetch_fide import HOST, PLAYER, fetch, parse_period, write_csv
from top20 import FIRST, LAST, REPLAY_START, players

RAW = DATA / "raw"


def normalized(name):
    """FIDE lists can differ in punctuation or capitalization."""
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", name).casefold())


def path_for(pid, filename):
    if pid == PLAYER:
        return filename
    return f"top20/{pid}/{filename}"


def read_or_download(pid, name, url, referer, download, *, post=False):
    relative = path_for(pid, name)
    return fetch(relative, url, referer, post=post, allow_network=download)


def charts(roster, download=False):
    records = []
    for p in roster:
        pid = p.fide_id
        chart = read_or_download(
            pid,
            "chart.json",
            f"/a_chart_data.phtml?event={pid}&period=0",
            f"/profile/{pid}/chart",
            download,
            post=True,
        )
        history = []
        for r in json.loads(chart):
            period = datetime.strptime(r["date_2"], "%Y-%b").date().isoformat()
            if FIRST <= period <= LAST:
                history.append(
                    {
                        "fide_id": pid,
                        "period": period,
                        "published": int(r["rating"]),
                        "games": int(r["period_games"]),
                    }
                )
        history.sort(key=lambda g: g["period"])
        if (
            len({g["period"] for g in history}) != 132
            or history[-1]["published"] != p.published
        ):
            raise ValueError(f"Check the chart for {p.name}")
        records.extend(history)
    return records


def report(row, download=False):
    pid, period = row["fide_id"], row["period"]
    page = read_or_download(
        pid,
        f"{period}.html",
        f"/a_indv_calculation.php?id_number={pid}&rating_period={period}&t=0",
        f"/calculations.phtml?id_number={pid}&period={period}&rating=0",
        download,
    )
    return parse_period(period, page, row["games"], include_k=True)


def archive(month, download):
    name = (
        "standard_"
        + datetime.strptime(month, "%Y-%m").strftime("%b%y").lower()
        + "frl.zip"
    )
    path = RAW / "fide" / name
    if not path.exists():
        if not download:
            raise FileNotFoundError(
                f"Missing {path}. Use --download to populate the cache."
            )
        path.parent.mkdir(parents=True, exist_ok=True)
        time.sleep(2)
        request = Request(
            HOST + "/download/" + name,
            headers={
                "User-Agent": "elo-investigation (github.com/actionatadistance/elo-investigation)"
            },
        )
        with urlopen(request, timeout=120) as f:
            data = f.read()
        if data[:2] != b"PK":
            raise ValueError(f"Invalid archive {name}")
        path.write_bytes(data)
    return path


def name_key(value):
    return value.lower().translate(None, b" -.,()_'`")


def list_rows(path, wanted=None):
    """Read the fixed-width FIDE text file in a monthly standard archive."""
    names = (
        None
        if wanted is None
        else {name_key(name.encode("latin-1")) for name in wanted}
    )
    with ZipFile(path) as z, z.open(z.namelist()[0]) as f:
        header = next(f)
        # FIDE inserted the FOA column in 2016, shifting later fields.
        column = header.index(path.name[9:14].upper().encode())
        flags = header.index(b"Flag")
        for line in f:
            name = line[15:76].strip()
            if names is not None and name_key(name) not in names:
                continue
            value = line[column : column + 5]
            if value.strip().isdigit() and line[:15].strip().isdigit():
                yield (
                    int(line[:15]),
                    name.decode("latin-1"),
                    int(value),
                    line[flags:].strip(),
                )


def check_roster(roster, download):
    active = [
        (pid, name, r)
        for pid, name, r, flag in list_rows(archive(LAST[:7], download))
        if r >= 2700 and b"i" not in flag
    ]
    active.sort(key=lambda entry: -entry[2])
    if [(p.fide_id, p.name, p.published) for p in roster] != active[:20]:
        raise ValueError("Roster differs from the active December 2026 list")


def originals(games, download=False):
    """Restore reported 400-point adjustments from the tournament's opening list."""
    wanted = defaultdict(set)
    for game in games:
        if game["capped"]:
            wanted[game["event_start"][:7]].add(game["opponent"])
    overrides = {
        (r["month"], r["opponent"]): (r["archive_name"], int(r["fide_id"]))
        for r in rows("top20_ids.csv")
    }
    restored = {}
    for month, names in sorted(wanted.items(), reverse=True):
        targets = {n: overrides.get((month, n), (n, None)) for n in names}
        people = defaultdict(set)
        archive_names = {name for name, _ in targets.values()}
        for pid, name, rating, _ in list_rows(archive(month, download), archive_names):
            people[normalized(name)].add((pid, rating))
        for name, (target, expected_id) in targets.items():
            options = [
                (pid, rating)
                for pid, rating in people[normalized(target)]
                if expected_id is None or pid == expected_id
            ]
            if len(options) != 1:
                raise ValueError(
                    f"Ambiguous or missing rating in {month} for {name}: {options}"
                )
            restored[month, name] = options[0]
    return restored


def export_games(games, roster, restored):
    peers = {normalized(p.name): p.fide_id for p in roster}
    # Both spellings appear in the same September 2026 rating period.
    for name in ("R, Praggnanandhaa", "Rameshbabu, Praggnanandhaa"):
        peers[normalized(name)] = 25059530
    peers[normalized("Dominguez, Leinier")] = 3503240
    for g in games:
        used = g["opponent_rating_used"]
        opponent = used
        source_id = ""
        if g["capped"]:
            source_id, opponent = restored[g["event_start"][:7], g["opponent"]]
            if abs(g["rating"] - used) != 400 or abs(g["rating"] - opponent) < 400:
                raise ValueError(f"Check capped opponent {g}")
        if g["expected"] * 100 != expected_percent(g["rating"] - used):
            raise ValueError(f"Check expected score {g}")
        yield {
            "fide_id": g["fide_id"],
            "period": g["period"],
            "event_id": g["event_id"],
            "event_start": g["event_start"],
            "rating": g["rating"],
            "k": g["k"],
            "peer_id": peers.get(normalized(g["opponent"]), ""),
            "opponent_rating": opponent,
            "opponent_rating_used": used,
            "archive_id": source_id,
            "color": g["color"],
            "score": g["score"],
            "expected_pct": int(g["expected"] * 100),
        }


def check_peers(records):
    """Every recorded meeting between cohort members needs a matching result."""
    # Cross-source meetings can use different event identifiers.
    reconstructed = {(r["period"], r["fide_id"]) for r in records if r.get("twic_game")}

    def event_key(r):
        t = r["period"]
        if (t, r["fide_id"]) in reconstructed or (t, r["peer_id"]) in reconstructed:
            return None
        return r["event_id"]

    pairs = Counter(
        (
            r["period"],
            event_key(r),
            r["fide_id"],
            r["peer_id"],
            r["color"],
            float(r["score"]),
        )
        for r in records
        if r["peer_id"]
    )
    for (t, event, pid, other, color, score), count in pairs.items():
        reverse = "black" if color == "white" else "white"
        if pairs[t, event, other, pid, reverse, 1 - score] != count:
            raise ValueError(
                f"Unpaired result in {t} event {event} for {pid} vs {other}"
            )


def write_games(records):
    path = DATA / "top20_games.csv.gz"
    temp = path.with_suffix(".tmp")
    with (
        temp.open("wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed,
        io.TextIOWrapper(compressed, encoding="ascii", newline="") as output,
    ):
        writer = csv.DictWriter(
            output, fieldnames=records[0].keys(), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download", action="store_true", help="Allow network access for missing files"
    )
    parser.add_argument(
        "--supplement",
        action="store_true",
        help="Use the archived TWIC selection for the designated early reports",
    )
    args = parser.parse_args()
    roster = players()
    check_roster(roster, args.download)
    lists = charts(roster, args.download)
    jobs = [row for row in lists if row["period"] > REPLAY_START and row["games"]]
    additional = []
    if args.supplement:
        from extract_twic import extract, validate

        additional = list(extract(args.download))
        supplemented = validate(additional)
        jobs = [r for r in jobs if (r["fide_id"], r["period"]) not in supplemented]
    games = []
    for row in sorted(jobs, key=lambda g: g["period"], reverse=True):
        print(f"Checking {row['period']} for {row['fide_id']}", file=sys.stderr)
        entries = report(row, args.download)
        games.extend(g | {"fide_id": row["fide_id"]} for g in entries)
    games.sort(key=lambda g: (g["fide_id"], g["period"], g["event_id"]))
    restored = originals(games, args.download)
    records = list(export_games(games, roster, restored))
    if additional:
        for r in records:
            r["twic_game"] = ""
        records.extend(additional)
        records.sort(key=lambda r: (r["fide_id"], r["period"], str(r["event_id"])))
    check_peers(records)
    write_games(records)
    write_csv("top20_lists.csv", lists)
    print(
        f"Rebuilt {len(records):,} player results from {len(jobs):,} individual reports "
        f"and {len(additional):,} TWIC results"
    )


if __name__ == "__main__":
    main()
