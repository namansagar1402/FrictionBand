"""Polite downloader for NSE F&O bhavcopy archives.

A plan is a list of candidate lists: for each wanted trading day, the dates to
try in order until one is available (an expiry moves to the prior day when its
usual weekday is a holiday). A sound archive already on disk is never
re-fetched; a damaged one is fetched again. Every attempt is appended to
``<out_dir>/manifest.jsonl`` with its status, size, SHA-256 and UTC time.

Only "not found" moves on to the next candidate day. Any other failure is an
error for that wanted day, and a run of consecutive errors stops the whole
download with ``FetchAborted`` rather than keep asking a server that is
refusing or failing.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import http.client
import io
import json
import logging
import os
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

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
KIND_OLD = "old"
KIND_UDIFF = "udiff"
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
DELAY_SECONDS = 1.5
TIMEOUT_SECONDS = 40
MAX_RETRIES = 2
MAX_CONSECUTIVE_ERRORS = 5     # error results in a row before the whole run is abandoned
HTTP_NOT_FOUND = 404
HTTP_OK_STATUSES = (200, 206)
HTTP_CLIENT_ERRORS = range(400, 500)   # refusals such as 401 and 403: asking again will not help
TRANSPORT_ERRORS = (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException)
UNREADABLE_ZIP_ERRORS = (zipfile.BadZipFile, zipfile.LargeZipFile, zlib.error, EOFError,
                         NotImplementedError, RuntimeError, ValueError)
PARTIAL_SUFFIX = ".part"
MANIFEST_NAME = "manifest.jsonl"
MANIFEST_TIMESTAMP_KEY = "timestamp"
THURSDAY = 3
SATURDAY = 5
HOLIDAY_FALLBACK_DAYS = 3      # the usual expiry weekday and the two days before it
PRIOR_DAY_CANDIDATES = 3
STATUS_OK = "ok"
STATUS_CACHED = "cached"
STATUS_NOT_FOUND = "not_found"
STATUS_ERROR = "error"

logger = logging.getLogger(__name__)

Plan = list[list[dt.date]]
Fetcher = Callable[[str], tuple[int, bytes]]
Sleeper = Callable[[float], None]
Clock = Callable[[], dt.datetime]


class FetchAborted(RuntimeError):
    """The run was abandoned after too many consecutive errors; ``counts`` is the tally so far."""

    def __init__(self, counts: dict[str, int], last_error: str) -> None:
        super().__init__(f"gave up after {MAX_CONSECUTIVE_ERRORS} consecutive errors "
                         f"(last: {last_error or 'unknown'}); counts so far: {counts}")
        self.counts = counts
        self.last_error = last_error


@dataclass(frozen=True)
class FetchRecord:
    """Outcome of one download attempt; one line of the manifest."""

    day: dt.date
    url: str
    file: str
    status: str
    size: int | None = None
    sha256: str | None = None
    error: str | None = None

    def to_manifest(self) -> dict[str, str | int]:
        line: dict[str, str | int] = {"date": self.day.isoformat(), "url": self.url, "file": self.file,
                                      "status": self.status}
        optional = (("bytes", self.size), ("sha256", self.sha256), ("error", self.error))
        return {**line, **{key: value for key, value in optional if value is not None}}


DayFetcher = Callable[[str, dt.date, Path], FetchRecord]


def url_for(kind: str, day: dt.date) -> str:
    if kind == KIND_OLD:
        return OLD_URL.format(year=day.year, mon=MONTHS[day.month - 1], day=f"{day.day:02d}")
    if kind == KIND_UDIFF:
        return UDIFF_URL.format(ymd=f"{day.year:04d}{day.month:02d}{day.day:02d}")
    raise ValueError(f"unknown kind: {kind}")


def local_path(kind: str, day: dt.date, out_dir: Path) -> Path:
    return out_dir / url_for(kind, day).rsplit("/", 1)[1]


def fetch_once(url: str) -> tuple[int, bytes]:
    """One HTTP GET; an HTTP error status is returned, a transport failure is raised."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, b""


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def is_valid_zip(body: bytes) -> bool:
    """A complete archive: readable directory, at least one member, every checksum intact."""
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            return bool(archive.namelist()) and archive.testzip() is None
    except UNREADABLE_ZIP_ERRORS:
        return False


def has_valid_archive(dest: Path) -> bool:
    """Whether ``dest`` holds a sound archive; a damaged file counts as absent."""
    if not dest.exists():
        return False
    if is_valid_zip(dest.read_bytes()):
        return True
    logger.warning("%s on disk is not a valid zip; fetching it again", dest.name)
    return False


def save_atomically(dest: Path, body: bytes) -> None:
    """Write beside ``dest`` and move into place, so ``dest`` is never a partial file."""
    partial = dest.with_name(dest.name + PARTIAL_SUFFIX)
    try:
        partial.write_bytes(body)
        os.replace(partial, dest)
    except OSError:
        partial.unlink(missing_ok=True)
        raise


def try_fetch(url: str, fetch: Fetcher) -> tuple[int | None, bytes, str]:
    """One request as (status, body, failure text); a transport failure has no status."""
    try:
        status, body = fetch(url)
    except TRANSPORT_ERRORS as error:
        return None, b"", repr(error)
    if status in HTTP_OK_STATUSES:
        return status, body, f"http {status}, {len(body)} bytes, not a valid zip"
    return status, body, f"http {status}"


def is_retryable(status: int | None) -> bool:
    """Transport failures, server errors and damaged bodies may clear; a client error will not."""
    return status is None or status not in HTTP_CLIENT_ERRORS


def fetch_day(kind: str, day: dt.date, out_dir: Path, *, fetch: Fetcher = fetch_once,
              sleep: Sleeper = time.sleep) -> FetchRecord:
    """Download one day's archive unless a sound copy is on disk; retry only transient failures."""
    url = url_for(kind, day)
    dest = out_dir / url.rsplit("/", 1)[1]
    if has_valid_archive(dest):
        return FetchRecord(day, url, dest.name, STATUS_CACHED, size=dest.stat().st_size)

    failure = ""
    for attempt in range(MAX_RETRIES + 1):
        status, body, failure = try_fetch(url, fetch)
        if status == HTTP_NOT_FOUND:
            return FetchRecord(day, url, dest.name, STATUS_NOT_FOUND)
        if status in HTTP_OK_STATUSES and is_valid_zip(body):
            save_atomically(dest, body)
            return FetchRecord(day, url, dest.name, STATUS_OK, size=len(body),
                               sha256=hashlib.sha256(body).hexdigest())
        logger.warning("%s attempt %d failed: %s", dest.name, attempt + 1, failure)
        if not is_retryable(status) or attempt == MAX_RETRIES:
            break
        sleep(DELAY_SECONDS * (attempt + 2))
    return FetchRecord(day, url, dest.name, STATUS_ERROR, error=failure)


def daterange(start: dt.date, end: dt.date) -> Iterator[dt.date]:
    day = start
    while day <= end:
        yield day
        day += dt.timedelta(days=1)


def previous_weekdays(day: dt.date, count: int) -> list[dt.date]:
    found: list[dt.date] = []
    cursor = day
    while len(found) < count:
        cursor -= dt.timedelta(days=1)
        if cursor.weekday() < SATURDAY:
            found.append(cursor)
    return found


def expiry_candidates(thursday: dt.date) -> list[dt.date]:
    return [thursday - dt.timedelta(days=offset) for offset in range(HOLIDAY_FALLBACK_DAYS)]


def dates_plan(days: Iterable[dt.date]) -> Plan:
    return [[day] for day in days]


def weekday_plan(start: dt.date, end: dt.date) -> Plan:
    return [[day] for day in daterange(start, end) if day.weekday() < SATURDAY]


def thursday_plan(start: dt.date, end: dt.date) -> Plan:
    """Weekly expiries: each Thursday, falling back to the two prior days if it was a holiday."""
    return [expiry_candidates(day) for day in daterange(start, end) if day.weekday() == THURSDAY]


def prior_day_plan(kind: str, out_dir: Path, start: dt.date, end: dt.date) -> Plan:
    """For each weekly expiry already downloaded, the candidates for the trading day before it."""
    plan: Plan = []
    for thursday in (day for day in daterange(start, end) if day.weekday() == THURSDAY):
        expiry = next((day for day in expiry_candidates(thursday) if local_path(kind, day, out_dir).exists()),
                      None)
        if expiry is not None:
            plan.append(previous_weekdays(expiry, PRIOR_DAY_CANDIDATES))
    return plan


def error_streak(streak: int, status: str) -> int:
    """Consecutive errors so far; a cached file says nothing about the server, so it changes nothing."""
    if status == STATUS_ERROR:
        return streak + 1
    return streak if status == STATUS_CACHED else 0


def run(kind: str, out_dir: Path, plan: Plan, *, fetch_one: DayFetcher = fetch_day,
        sleep: Sleeper = time.sleep, now: Clock = utc_now) -> dict[str, int]:
    """Work through a plan, appending every attempt to the manifest; returns counts by status.

    Only "not found" moves on to the next candidate day; an error ends that wanted
    day. Raises ``FetchAborted`` after ``MAX_CONSECUTIVE_ERRORS`` errors in a row.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    streak = 0
    with (out_dir / MANIFEST_NAME).open("a", encoding="utf-8") as log:
        for candidates in plan:
            for day in candidates:
                record = fetch_one(kind, day, out_dir)
                stamp = now().isoformat(timespec="seconds")
                log.write(json.dumps({**record.to_manifest(), MANIFEST_TIMESTAMP_KEY: stamp}) + "\n")
                log.flush()
                counts = {**counts, record.status: counts.get(record.status, 0) + 1}
                logger.info("%s %s %s", record.day.isoformat(), record.status, record.size or "")
                streak = error_streak(streak, record.status)
                if streak >= MAX_CONSECUTIVE_ERRORS:
                    raise FetchAborted(counts, record.error or "")
                if record.status != STATUS_CACHED:
                    sleep(DELAY_SECONDS)
                if record.status != STATUS_NOT_FOUND:
                    break
    return counts
