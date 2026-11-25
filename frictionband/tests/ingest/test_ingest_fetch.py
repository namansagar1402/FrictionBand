"""Downloader: URL building, plan building, retries and bookkeeping. Nothing here touches the network."""
from __future__ import annotations

import datetime as dt
import functools
import hashlib
import http.client
import io
import json
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

from frictionband.ingest import fetch
from frictionband.ingest.fetch import FetchRecord

DAY = dt.date(2025, 12, 1)
DAY_FILE = "BhavCopy_NSE_FO_0_0_0_20251201_F_0000.csv.zip"
FIXED_NOW = dt.datetime(2026, 11, 25, 10, 30, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """A test that reaches the real opener fails instead of sending a request."""
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError(f"network access attempted: {args!r}")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)


def forbid_network(url: str) -> tuple[int, bytes]:
    raise AssertionError(f"network access attempted: {url}")


def no_sleep(seconds: float) -> None:
    return None


def zip_bytes(text: str = "a,b\n1,2\n", compression: int = zipfile.ZIP_DEFLATED) -> bytes:
    """A small but real archive holding one CSV member."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression) as archive:
        archive.writestr("day.csv", text)
    return buffer.getvalue()


def empty_zip_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w"):
        pass
    return buffer.getvalue()


def zip_with_damaged_member() -> bytes:
    """Readable directory, but the stored member no longer matches its checksum."""
    good = zip_bytes("payload-payload-payload", compression=zipfile.ZIP_STORED)
    return good.replace(b"payload-payload-payload", b"payload-PAYLOAD-payload", 1)


class ScriptedFetcher:
    """Answers each request with the next scripted reply; an exception reply is raised."""

    def __init__(self, *replies: tuple[int, bytes] | BaseException) -> None:
        self.replies = list(replies)
        self.calls: list[str] = []

    def __call__(self, url: str) -> tuple[int, bytes]:
        self.calls.append(url)
        reply = self.replies[min(len(self.calls), len(self.replies)) - 1]
        if isinstance(reply, BaseException):
            raise reply
        return reply


def manifest_lines(out_dir: Path) -> list[dict]:
    text = (out_dir / "manifest.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def record_with(statuses: dict[dt.date, str]) -> Callable[[str, dt.date, Path], FetchRecord]:
    def fake_fetch_day(kind: str, day: dt.date, out_dir: Path) -> FetchRecord:
        status = statuses[day]
        return FetchRecord(day=day, url="u", file="f", status=status,
                           error="http 503" if status == "error" else None)
    return fake_fetch_day


def weekly_days(count: int, start: dt.date = dt.date(2019, 8, 1)) -> list[dt.date]:
    return [start + dt.timedelta(weeks=index) for index in range(count)]


# ----------------------------------------------------------------------- urls

def test_url_for_old_format_uses_upper_case_month_folder_and_file_name() -> None:
    url = fetch.url_for("old", dt.date(2019, 8, 29))

    assert url == ("https://nsearchives.nseindia.com/content/historical/DERIVATIVES/"
                   "2019/AUG/fo29AUG2019bhav.csv.zip")


def test_url_for_old_format_zero_pads_the_day() -> None:
    url = fetch.url_for("old", dt.date(2020, 4, 1))

    assert url.endswith("/2020/APR/fo01APR2020bhav.csv.zip")


def test_url_for_udiff_uses_compact_iso_date() -> None:
    url = fetch.url_for("udiff", dt.date(2025, 12, 1))

    assert url == "https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_20251201_F_0000.csv.zip"


def test_url_for_rejects_unknown_kind() -> None:
    with pytest.raises(ValueError, match="unknown kind"):
        fetch.url_for("bse", dt.date(2025, 12, 1))


# ---------------------------------------------------------------------- plans

def test_weekday_plan_skips_weekends_and_has_one_candidate_per_day() -> None:
    plan = fetch.weekday_plan(dt.date(2025, 12, 5), dt.date(2025, 12, 9))

    assert plan == [[dt.date(2025, 12, 5)], [dt.date(2025, 12, 8)], [dt.date(2025, 12, 9)]]


def test_thursday_plan_falls_back_to_the_two_prior_days_for_holidays() -> None:
    plan = fetch.thursday_plan(dt.date(2019, 8, 26), dt.date(2019, 9, 6))

    assert plan == [
        [dt.date(2019, 8, 29), dt.date(2019, 8, 28), dt.date(2019, 8, 27)],
        [dt.date(2019, 9, 5), dt.date(2019, 9, 4), dt.date(2019, 9, 3)],
    ]


def test_dates_plan_wraps_each_date_as_its_own_candidate_list() -> None:
    plan = fetch.dates_plan([dt.date(2019, 8, 29), dt.date(2019, 9, 5)])

    assert plan == [[dt.date(2019, 8, 29)], [dt.date(2019, 9, 5)]]


def test_prior_day_plan_lists_three_weekdays_before_each_downloaded_expiry(tmp_path: Path) -> None:
    fetch.local_path("old", dt.date(2019, 8, 29), tmp_path).write_bytes(b"PK")

    plan = fetch.prior_day_plan("old", tmp_path, dt.date(2019, 8, 26), dt.date(2019, 8, 30))

    assert plan == [[dt.date(2019, 8, 28), dt.date(2019, 8, 27), dt.date(2019, 8, 26)]]


def test_prior_day_plan_uses_holiday_shifted_expiry_and_steps_over_the_weekend(tmp_path: Path) -> None:
    # Thursday and Wednesday are missing, so the expiry on disk is Tuesday's.
    fetch.local_path("old", dt.date(2019, 8, 13), tmp_path).write_bytes(b"PK")

    plan = fetch.prior_day_plan("old", tmp_path, dt.date(2019, 8, 12), dt.date(2019, 8, 16))

    assert plan == [[dt.date(2019, 8, 12), dt.date(2019, 8, 9), dt.date(2019, 8, 8)]]


def test_prior_day_plan_is_empty_when_no_expiry_file_exists(tmp_path: Path) -> None:
    plan = fetch.prior_day_plan("old", tmp_path, dt.date(2019, 8, 26), dt.date(2019, 8, 30))

    assert plan == []


# ----------------------------------------------------------------- fetch_once

class FakeResponse:
    status = 200

    def __init__(self, body: bytes) -> None:
        self.body = body

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def test_fetch_once_sends_a_browser_user_agent_and_a_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[urllib.request.Request, float]] = []

    def fake_urlopen(request: urllib.request.Request, timeout: float) -> FakeResponse:
        seen.append((request, timeout))
        return FakeResponse(b"body")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)

    result = fetch.fetch_once("https://example.invalid/file.zip")

    request, timeout = seen[0]
    assert result == (200, b"body")
    assert request.full_url == "https://example.invalid/file.zip"
    assert request.get_header("User-agent", "").startswith("Mozilla/5.0")
    assert timeout == fetch.TIMEOUT_SECONDS


def test_fetch_once_returns_an_http_error_status_instead_of_raising(monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(request: urllib.request.Request, timeout: float) -> FakeResponse:
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", http.client.HTTPMessage(), None)

    monkeypatch.setattr(urllib.request, "urlopen", refused)

    assert fetch.fetch_once("https://example.invalid/file.zip") == (403, b"")


# ------------------------------------------------------------------ fetch_day

def test_fetch_day_never_refetches_an_existing_valid_file(tmp_path: Path) -> None:
    day = dt.date(2019, 8, 29)
    existing = zip_bytes("already here")
    fetch.local_path("old", day, tmp_path).write_bytes(existing)

    record = fetch.fetch_day("old", day, tmp_path, fetch=forbid_network, sleep=no_sleep)

    assert record.status == "cached"
    assert record.size == len(existing)
    assert fetch.local_path("old", day, tmp_path).read_bytes() == existing


def test_fetch_day_saves_a_zip_body_and_records_its_hash(tmp_path: Path) -> None:
    body = zip_bytes()

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=lambda url: (200, body), sleep=no_sleep)

    assert record.status == "ok"
    assert record.size == len(body)
    assert record.sha256 == hashlib.sha256(body).hexdigest()
    assert [path.name for path in tmp_path.iterdir()] == [DAY_FILE]
    assert (tmp_path / DAY_FILE).read_bytes() == body


BAD_BODIES = {
    "html block page": b"<html>blocked</html>",
    "zip magic then junk": b"PK\x03\x04payload",
    "truncated archive": zip_bytes("x" * 400)[:60],
    "archive with no members": empty_zip_bytes(),
    "member fails its checksum": zip_with_damaged_member(),
}


@pytest.mark.parametrize("body", BAD_BODIES.values(), ids=BAD_BODIES.keys())
def test_fetch_day_rejects_a_body_that_is_not_a_sound_archive_and_writes_nothing(
        tmp_path: Path, body: bytes) -> None:
    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=lambda url: (200, body), sleep=no_sleep)

    assert record.status == "error"
    assert "not a valid zip" in (record.error or "")
    assert list(tmp_path.iterdir()) == []


def test_fetch_day_writes_through_a_temporary_file_in_the_same_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    moves: list[tuple[Path, Path, bool]] = []
    real_replace = fetch.os.replace

    def spying_replace(source: Path, target: Path) -> None:
        moves.append((Path(source), Path(target), Path(target).exists()))
        real_replace(source, target)

    monkeypatch.setattr(fetch.os, "replace", spying_replace)

    fetch.fetch_day("udiff", DAY, tmp_path, fetch=lambda url: (200, zip_bytes()), sleep=no_sleep)

    (source, target, target_existed_before_the_move), = moves
    assert target == tmp_path / DAY_FILE
    assert source.parent == tmp_path and source != target
    assert not source.name.endswith(".zip")                    # never picked up by the studies' *.zip glob
    assert not target_existed_before_the_move
    assert [path.name for path in tmp_path.iterdir()] == [DAY_FILE]


def test_fetch_day_leaves_no_partial_file_when_the_final_move_fails(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_replace(source: Path, target: Path) -> None:
        raise PermissionError("target is locked")

    monkeypatch.setattr(fetch.os, "replace", failing_replace)

    with pytest.raises(PermissionError):
        fetch.fetch_day("udiff", DAY, tmp_path, fetch=lambda url: (200, zip_bytes()), sleep=no_sleep)

    assert list(tmp_path.iterdir()) == []


def test_fetch_day_refetches_and_overwrites_a_corrupt_existing_file(tmp_path: Path) -> None:
    (tmp_path / DAY_FILE).write_bytes(b"PK\x03\x04 half a download")
    body = zip_bytes("fresh")
    fetcher = ScriptedFetcher((200, body))

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=fetcher, sleep=no_sleep)

    assert len(fetcher.calls) == 1
    assert record.status == "ok"
    assert (tmp_path / DAY_FILE).read_bytes() == body


def test_fetch_day_does_not_report_a_corrupt_existing_file_as_cached_when_the_refetch_fails(
        tmp_path: Path) -> None:
    (tmp_path / DAY_FILE).write_bytes(b"PK\x03\x04 half a download")

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=ScriptedFetcher((403, b"")), sleep=no_sleep)

    assert record.status == "error"


def test_fetch_day_reports_not_found_without_retrying(tmp_path: Path) -> None:
    fetcher = ScriptedFetcher((404, b""))
    slept: list[float] = []

    record = fetch.fetch_day("old", dt.date(2019, 8, 15), tmp_path, fetch=fetcher, sleep=slept.append)

    assert record.status == "not_found"
    assert len(fetcher.calls) == 1
    assert slept == []


@pytest.mark.parametrize("status", [401, 403])
def test_fetch_day_does_not_retry_a_refused_request(tmp_path: Path, status: int) -> None:
    fetcher = ScriptedFetcher((status, b""))
    slept: list[float] = []

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=fetcher, sleep=slept.append)

    assert record.status == "error"
    assert f"http {status}" in (record.error or "")
    assert len(fetcher.calls) == 1
    assert slept == []


def test_fetch_day_retries_a_server_error_a_bounded_number_of_times_with_growing_pauses(
        tmp_path: Path) -> None:
    fetcher = ScriptedFetcher((503, b""))
    slept: list[float] = []

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=fetcher, sleep=slept.append)

    assert record.status == "error"
    assert "http 503" in (record.error or "")
    assert len(fetcher.calls) == fetch.MAX_RETRIES + 1
    assert slept == [fetch.DELAY_SECONDS * 2, fetch.DELAY_SECONDS * 3]
    assert list(tmp_path.iterdir()) == []


def test_fetch_day_succeeds_on_a_retry_after_a_server_error(tmp_path: Path) -> None:
    body = zip_bytes()
    fetcher = ScriptedFetcher((502, b""), (200, body))
    slept: list[float] = []

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=fetcher, sleep=slept.append)

    assert record.status == "ok"
    assert len(fetcher.calls) == 2
    assert slept == [fetch.DELAY_SECONDS * 2]
    assert (tmp_path / DAY_FILE).read_bytes() == body


TRANSPORT_FAILURES = {
    "url error": urllib.error.URLError("name resolution failed"),
    "timeout": TimeoutError("timed out"),
    "connection reset": ConnectionResetError("reset by peer"),
    "incomplete read": http.client.IncompleteRead(b"PK\x03", 9000),
    "remote disconnected": http.client.RemoteDisconnected("closed without response"),
}


@pytest.mark.parametrize("failure", TRANSPORT_FAILURES.values(), ids=TRANSPORT_FAILURES.keys())
def test_fetch_day_retries_a_transport_failure_and_then_reports_it(
        tmp_path: Path, failure: Exception) -> None:
    fetcher = ScriptedFetcher(failure)
    slept: list[float] = []

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=fetcher, sleep=slept.append)

    assert record.status == "error"
    assert type(failure).__name__ in (record.error or "")
    assert len(fetcher.calls) == fetch.MAX_RETRIES + 1
    assert slept == [fetch.DELAY_SECONDS * 2, fetch.DELAY_SECONDS * 3]


def test_fetch_day_recovers_when_a_transport_failure_clears(tmp_path: Path) -> None:
    body = zip_bytes()
    fetcher = ScriptedFetcher(http.client.IncompleteRead(b"PK", 100), TimeoutError("timed out"), (200, body))

    record = fetch.fetch_day("udiff", DAY, tmp_path, fetch=fetcher, sleep=no_sleep)

    assert record.status == "ok"
    assert len(fetcher.calls) == 3
    assert (tmp_path / DAY_FILE).read_bytes() == body


# ------------------------------------------------------------------- manifest

def test_manifest_line_keeps_the_pilot_keys_and_omits_empty_fields() -> None:
    record = FetchRecord(day=dt.date(2019, 8, 29), url="u", file="f.zip", status="ok", size=7, sha256="ab")

    assert record.to_manifest() == {"date": "2019-08-29", "url": "u", "file": "f.zip", "status": "ok",
                                    "bytes": 7, "sha256": "ab"}


def test_run_stamps_each_manifest_line_with_the_utc_time(tmp_path: Path) -> None:
    day = dt.date(2019, 8, 29)

    fetch.run("old", tmp_path, [[day]], fetch_one=record_with({day: "ok"}), sleep=no_sleep,
              now=lambda: FIXED_NOW)

    assert manifest_lines(tmp_path) == [{"date": "2019-08-29", "url": "u", "file": "f", "status": "ok",
                                         "timestamp": "2026-11-25T10:30:00+00:00"}]


def test_run_uses_the_utc_clock_by_default(tmp_path: Path) -> None:
    day = dt.date(2019, 8, 29)
    before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)

    fetch.run("old", tmp_path, [[day]], fetch_one=record_with({day: "ok"}), sleep=no_sleep)

    stamp = dt.datetime.fromisoformat(manifest_lines(tmp_path)[0]["timestamp"])
    assert stamp.utcoffset() == dt.timedelta(0)
    assert before <= stamp <= dt.datetime.now(dt.timezone.utc)


# ------------------------------------------------------------------------ run

def test_run_appends_to_manifest_and_stops_at_first_available_candidate(tmp_path: Path) -> None:
    thursday, wednesday, tuesday = dt.date(2019, 8, 15), dt.date(2019, 8, 14), dt.date(2019, 8, 13)
    statuses = {thursday: "not_found", wednesday: "ok", tuesday: "ok"}
    slept: list[float] = []
    (tmp_path / "manifest.jsonl").write_text('{"date":"earlier"}\n', encoding="utf-8")

    counts = fetch.run("old", tmp_path, [[thursday, wednesday, tuesday]], fetch_one=record_with(statuses),
                       sleep=slept.append)

    assert counts == {"not_found": 1, "ok": 1}
    assert [line["date"] for line in manifest_lines(tmp_path)] == ["earlier", "2019-08-15", "2019-08-14"]
    assert slept == [fetch.DELAY_SECONDS, fetch.DELAY_SECONDS]


def test_run_does_not_treat_an_error_as_a_holiday(tmp_path: Path) -> None:
    thursday, wednesday, tuesday = dt.date(2019, 8, 15), dt.date(2019, 8, 14), dt.date(2019, 8, 13)
    next_thursday = dt.date(2019, 8, 22)
    statuses = {thursday: "error", wednesday: "ok", tuesday: "ok", next_thursday: "ok"}

    counts = fetch.run("old", tmp_path, [[thursday, wednesday, tuesday], [next_thursday]],
                       fetch_one=record_with(statuses), sleep=no_sleep)

    assert counts == {"error": 1, "ok": 1}
    assert [(line["date"], line["status"]) for line in manifest_lines(tmp_path)] == [
        ("2019-08-15", "error"), ("2019-08-22", "ok")]


def test_run_pauses_between_requests_but_not_after_a_cached_file(tmp_path: Path) -> None:
    first, second, third = weekly_days(3)
    slept: list[float] = []

    counts = fetch.run("old", tmp_path / "new", [[first], [second], [third]],
                       fetch_one=record_with({first: "ok", second: "cached", third: "not_found"}),
                       sleep=slept.append)

    assert counts == {"ok": 1, "cached": 1, "not_found": 1}
    assert slept == [fetch.DELAY_SECONDS, fetch.DELAY_SECONDS]
    assert (tmp_path / "new" / "manifest.jsonl").exists()


def test_run_gives_up_on_a_server_that_refuses_every_request(tmp_path: Path) -> None:
    refusing = ScriptedFetcher((403, b""))
    plan = fetch.thursday_plan(dt.date(2019, 6, 3), dt.date(2019, 8, 30))
    fetch_one = functools.partial(fetch.fetch_day, fetch=refusing, sleep=no_sleep)

    with pytest.raises(fetch.FetchAborted) as raised:
        fetch.run("old", tmp_path, plan, fetch_one=fetch_one, sleep=no_sleep)

    assert len(plan) == 13
    assert len(refusing.calls) == fetch.MAX_CONSECUTIVE_ERRORS == 5
    assert raised.value.counts == {"error": 5}
    assert "5 consecutive errors" in str(raised.value) and "http 403" in str(raised.value)
    assert isinstance(raised.value, RuntimeError)
    assert [line["status"] for line in manifest_lines(tmp_path)] == ["error"] * 5


def test_run_counts_only_consecutive_errors_towards_giving_up(tmp_path: Path) -> None:
    days = weekly_days(9)
    statuses = {day: "ok" if index == 4 else "error" for index, day in enumerate(days)}

    counts = fetch.run("old", tmp_path, fetch.dates_plan(days), fetch_one=record_with(statuses),
                       sleep=no_sleep)

    assert counts == {"error": 8, "ok": 1}


def test_run_does_not_let_a_cached_file_hide_a_failing_server(tmp_path: Path) -> None:
    days = weekly_days(8)
    statuses = {day: "cached" if index == 2 else "error" for index, day in enumerate(days)}

    with pytest.raises(fetch.FetchAborted) as raised:
        fetch.run("old", tmp_path, fetch.dates_plan(days), fetch_one=record_with(statuses), sleep=no_sleep)

    assert raised.value.counts == {"error": 5, "cached": 1}


def test_run_does_not_pause_again_once_it_has_given_up(tmp_path: Path) -> None:
    days = weekly_days(7)
    slept: list[float] = []

    with pytest.raises(fetch.FetchAborted):
        fetch.run("old", tmp_path, fetch.dates_plan(days),
                  fetch_one=record_with(dict.fromkeys(days, "error")), sleep=slept.append)

    assert slept == [fetch.DELAY_SECONDS] * (fetch.MAX_CONSECUTIVE_ERRORS - 1)
