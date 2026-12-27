"""Rebuild the Carlsen sample from the public FIDE standard rating reports."""

import csv
import json
import re
import sys
import time
from datetime import datetime
from decimal import Decimal
from html import unescape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent / "data"
HOST = "https://ratings.fide.com"
PLAYER = 1503014


def fetch(filename, url, referer, *, post=False, allow_network=True):
    """Cache the same requests as FIDE's chart and individual calculations pages."""
    path = DATA / "raw" / filename
    if path.exists():
        cached = path.read_text(encoding="utf-8-sig")
        if cached.lstrip("\ufeff").strip():
            return cached
    if not allow_network:
        raise FileNotFoundError(
            f"Missing or empty {filename}. Use --download to populate the cache."
        )
    request = Request(
        HOST + url,
        data=b"" if post else None,
        headers={
            "Referer": HOST + referer,
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": "elo-investigation (github.com/actionatadistance/elo-investigation)",
        },
    )
    for delay in (2, 15, 60):
        if delay > 2:
            print(f"Retrying {filename} in {delay}s", file=sys.stderr)
        time.sleep(delay)
        try:
            with urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8-sig").lstrip("\ufeff")
        except HTTPError as exc:
            if exc.code == 429:
                retry = exc.headers.get("Retry-After")
                hint = f" FIDE returned Retry-After {retry}." if retry else ""
                raise RuntimeError(
                    f"FIDE rate limit reached while fetching {filename}.{hint} "
                    "Wait before resuming. Previously cached reports are intact."
                ) from exc
            if exc.code < 500:
                raise
            continue
        except (URLError, TimeoutError):
            continue
        # FIDE can return HTTP 200 with only a byte order mark.
        if (post and body.lstrip().startswith("[")) or "Standard Ratings" in body:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
            return body
    raise RuntimeError(
        f"Could not retrieve {filename} from FIDE. "
        "Rerun later to resume from the cached reports."
    )


def cells(row):
    """Read one row of FIDE's ten-column calculation table, removing markup."""
    fields = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.DOTALL)
    return [unescape(re.sub(r"<[^>]+>", "", text)).strip() for text in fields]


def parse_period(period, page, game_count, *, include_k=False):
    month = datetime.fromisoformat(period).strftime("%B %Y")
    if f"Standard Ratings {month}" not in page:
        raise ValueError(f"{period} is missing the standard rating report")
    games = []
    for event in page.split("/report.phtml?event=")[1:]:
        event_id = int(event.split("&", 1)[0])
        start, end = re.findall(r'dates_span">([\d-]+)', event)
        # A December event can be posted late, after the January baseline.
        if not "2015-12-01" <= start <= end < period <= "2026-12-01":
            raise ValueError(f"Check the date range for event {event_id}")
        rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", event, re.DOTALL)
        # When the player's K changes between events FIDE adds a note row.
        summary = next(
            (
                fields
                for fields in map(cells, rows)
                if len(fields) == 10 and fields[1].isdigit() and fields[6].isdigit()
            ),
            None,
        )
        if summary is None:
            raise ValueError(f"Missing summary for event {event_id}")
        event_games = []
        for row in rows:
            color = re.search(r'class="(white|black)_note"', row)
            if not color:
                continue
            fields = cells(row)
            score = Decimal(fields[5])
            # FIDE's unscaled chg is the actual score minus the expected score.
            expected = score - Decimal(fields[7])
            if fields[6] != "1" or score not in (0, 0.5, 1) or not 0 <= expected <= 1:
                raise ValueError(f"Invalid game in event {event_id}")
            event_games.append(
                {
                    "period": period,
                    "event_id": event_id,
                    "event_start": start,
                    "rating": int(summary[1]),
                    "opponent": fields[0],
                    "opponent_rating_used": int(fields[3].split()[0]),
                    "capped": int("*" in fields[3]),
                    "color": color[1],
                    "score": score,
                    "expected": expected,
                }
            )
            if include_k:
                k = int(fields[8])
                if k <= 0 or k * Decimal(fields[7]) != Decimal(fields[9]):
                    raise ValueError(f"Check the K factor in event {event_id}")
                event_games[-1]["k"] = k
        if (
            len(event_games) != int(summary[6])
            or sum(g["score"] for g in event_games) != Decimal(summary[5])
            or sum(g["score"] - g["expected"] for g in event_games)
            != Decimal(summary[7])
        ):
            raise ValueError(f"Event totals disagree for {event_id}")
        games.extend(event_games)
    if len(games) != game_count:
        raise ValueError(
            f"{period} has {len(games)} games, FIDE chart says {game_count}"
        )
    return games


def collect():
    chart = fetch(
        "chart.json",
        f"/a_chart_data.phtml?event={PLAYER}&period=0",
        f"/profile/{PLAYER}/chart",
        post=True,
    )
    # Every list after our starting rating up to and including December 2026.
    periods = {}
    for record in json.loads(chart):
        period = datetime.strptime(record["date_2"], "%Y-%b").date().isoformat()
        if "2016-02-01" <= period <= "2026-12-01":
            periods[period] = {
                "period": period,
                "games": int(record["period_games"]),
                "published": int(record["rating"]),
            }
    if len(periods) != 131:
        raise ValueError(
            f"Expected 131 monthly lists, found {len(periods)}. Check the cached chart."
        )

    games = []
    active = []
    for period, row in sorted(periods.items()):
        count = row["games"]
        if count:
            active.append(row)
            print(f"Checking {period} (games reported: {count})", file=sys.stderr)
            page = fetch(
                f"{period}.html",
                f"/a_indv_calculation.php?id_number={PLAYER}&rating_period={period}&t=0",
                f"/calculations.phtml?id_number={PLAYER}&period={period}&rating=0",
            )
            games.extend(parse_period(period, page, count))
    return games, active


def write_csv(name, records):
    output = DATA / name
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    print(f"Wrote {len(records)} rows to {output}")


if __name__ == "__main__":
    games, lists = collect()
    write_csv("carlsen.csv", [g for g in games if g["event_start"] < "2026"])
    write_csv("carlsen_2026.csv", [g for g in games if g["event_start"] >= "2026"])
    write_csv("published.csv", lists)
