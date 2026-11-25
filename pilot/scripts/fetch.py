"""Polite downloader for NSE F&O bhavcopy archives (pilot sample).

Usage:
  python -I fetch.py old   <out_dir> thursdays 2019-04-04 2020-01-30
  python -I fetch.py udiff <out_dir> weekdays  2025-12-01 2026-01-30
  python -I fetch.py old   <out_dir> dates 2019-08-29 [more dates...]

Files already present are never re-fetched. Every attempt is appended to
<out_dir>/manifest.jsonl with status, size and sha256.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
OLD_URL = (
    "https://nsearchives.nseindia.com/content/historical/DERIVATIVES/"
    "{year}/{mon}/fo{day}{mon}{year}bhav.csv.zip"
)
UDIFF_URL = (
    "https://nsearchives.nseindia.com/content/fo/"
    "BhavCopy_NSE_FO_0_0_0_{ymd}_F_0000.csv.zip"
)
DELAY_SECONDS = 1.5
TIMEOUT_SECONDS = 40
MAX_RETRIES = 2
ZIP_MAGIC = b"PK"


def url_for(kind: str, day: dt.date) -> str:
    if kind == "old":
        return OLD_URL.format(
            year=day.year, mon=day.strftime("%b").upper(), day=day.strftime("%d")
        )
    if kind == "udiff":
        return UDIFF_URL.format(ymd=day.strftime("%Y%m%d"))
    raise ValueError(f"unknown kind: {kind}")


def fetch_once(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, b""


def fetch_day(kind: str, day: dt.date, out_dir: pathlib.Path) -> dict:
    url = url_for(kind, day)
    dest = out_dir / url.rsplit("/", 1)[1]
    record = {"date": day.isoformat(), "url": url, "file": dest.name}
    if dest.exists():
        return {**record, "status": "cached", "bytes": dest.stat().st_size}

    last_error = ""
    for attempt in range(MAX_RETRIES + 1):
        try:
            status, body = fetch_once(url)
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            last_error = repr(error)
            time.sleep(DELAY_SECONDS * (attempt + 2))
            continue
        if status == 404:
            return {**record, "status": "not_found"}
        if status in (200, 206) and body.startswith(ZIP_MAGIC):
            dest.write_bytes(body)
            return {
                **record,
                "status": "ok",
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        last_error = f"http {status}, {len(body)} bytes, not a zip"
        time.sleep(DELAY_SECONDS * (attempt + 2))
    return {**record, "status": "error", "error": last_error}


def parse_day(text: str) -> dt.date:
    return dt.date.fromisoformat(text)


def local_path(kind: str, day: dt.date, out_dir: pathlib.Path) -> pathlib.Path:
    return out_dir / url_for(kind, day).rsplit("/", 1)[1]


def previous_weekdays(day: dt.date, count: int) -> list[dt.date]:
    found: list[dt.date] = []
    cursor = day
    while len(found) < count:
        cursor -= dt.timedelta(days=1)
        if cursor.weekday() < 5:
            found.append(cursor)
    return found


def prior_day_plan(kind: str, out_dir: pathlib.Path, start: dt.date, end: dt.date) -> list[list[dt.date]]:
    """For each weekly expiry already downloaded, the candidates for the trading day before it."""
    plan = []
    for thursday in (day for day in daterange(start, end) if day.weekday() == 3):
        candidates = [thursday - dt.timedelta(days=offset) for offset in range(3)]
        expiry = next((day for day in candidates if local_path(kind, day, out_dir).exists()), None)
        if expiry is not None:
            plan.append(previous_weekdays(expiry, 3))
    return plan


def daterange(start: dt.date, end: dt.date):
    day = start
    while day <= end:
        yield day
        day += dt.timedelta(days=1)


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__)
        return 2
    kind, out_dir, mode = argv[0], pathlib.Path(argv[1]), argv[2]
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = out_dir / "manifest.jsonl"

    if mode == "dates":
        plan = [[parse_day(text)] for text in argv[3:]]
    else:
        start, end = parse_day(argv[3]), parse_day(argv[4])
        if mode == "weekdays":
            plan = [[day] for day in daterange(start, end) if day.weekday() < 5]
        elif mode == "thursdays":
            # Expiry is Thursday; if that is a holiday it moves to the prior day.
            plan = [
                [day, day - dt.timedelta(days=1), day - dt.timedelta(days=2)]
                for day in daterange(start, end)
                if day.weekday() == 3
            ]
        elif mode == "prior_thursdays":
            plan = prior_day_plan(kind, out_dir, start, end)
        else:
            print(f"unknown mode: {mode}")
            return 2

    counts: dict[str, int] = {}
    with manifest.open("a", encoding="utf-8") as log:
        for candidates in plan:
            for day in candidates:
                record = fetch_day(kind, day, out_dir)
                log.write(json.dumps(record) + "\n")
                log.flush()
                counts[record["status"]] = counts.get(record["status"], 0) + 1
                print(record["date"], record["status"], record.get("bytes", ""), flush=True)
                if record["status"] != "cached":
                    time.sleep(DELAY_SECONDS)
                if record["status"] in ("ok", "cached"):
                    break
    print("summary:", json.dumps(counts))
    return 0 if not counts.get("error") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
