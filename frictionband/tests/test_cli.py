"""The command line is a thin layer: these tests check wiring, output shape and error handling.

The study commands run on tiny synthetic bhavcopy archives built here; nothing touches the network.
"""
from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import json
import urllib.request
import zipfile
from collections.abc import Iterable
from pathlib import Path

import pytest

from frictionband import cli
from frictionband.cli import main
from frictionband.ingest import fetch
from frictionband.study.test_a import CSV_FIELDS, run_test_a
from frictionband.study.test_b import WedgeDay, run_test_b

MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
OLD_HEADER = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,"
              "CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP,")
UDIFF_HEADER = ("TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,"
                "FininstrmActlXpryDt,StrkPric,OptnTp,FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,"
                "PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,TtlTradgVol,TtlTrfVal,"
                "TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4")
LAST_TAXED_EXPIRY = dt.date(2019, 8, 29)
WEEK = dt.timedelta(weeks=1)
LOT = 65

# (expiry, kind, strike, close, settle, contracts, open_interest), all NIFTY
OldLeg = tuple[dt.date, str, float, float, float, float, float]
# (expiry, kind, strike, close, lots), all NIFTY
UdiffLeg = tuple[dt.date, str, float, float, float]


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """A test that reaches the real opener fails instead of sending a request."""
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError(f"network access attempted: {args!r}")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)


def run_json(capsys: pytest.CaptureFixture[str], argv: list[str]) -> dict:
    code = main(argv)
    assert code == 0
    return json.loads(capsys.readouterr().out)


# ------------------------------------------------------- synthetic archives

def write_archive(path: Path, header: str, lines: Iterable[str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(path.name.removesuffix(".zip"), "\n".join((header, *lines)) + "\n")
    return path


def old_date(day: dt.date, upper: bool) -> str:
    month = MONTHS[day.month - 1]
    return f"{day.day:02d}-{month if upper else month.title()}-{day.year}"


def write_old_day(directory: Path, day: dt.date, legs: Iterable[OldLeg]) -> Path:
    lines = []
    for expiry, kind, strike, close, settle, contracts, open_interest in legs:
        instrument, option_type = ("FUTIDX", "XX") if kind == "FUT" else ("OPTIDX", kind)
        lines.append(f"{instrument},NIFTY,{old_date(expiry, False)},{strike:g},{option_type},0,0,0,{close!r},"
                     f"{settle!r},{contracts:g},0,{open_interest:g},0,{old_date(day, True)},")
    name = f"fo{day.day:02d}{MONTHS[day.month - 1]}{day.year}bhav.csv.zip"
    return write_archive(directory / name, OLD_HEADER, lines)


def write_udiff_day(directory: Path, day: dt.date, legs: Iterable[UdiffLeg]) -> Path:
    lines = []
    for expiry, kind, strike, close, lots in legs:
        is_future = kind == "FUT"
        lines.append(f"{day.isoformat()},{day.isoformat()},FO,NSE,{'IDF' if is_future else 'IDO'},1,,NIFTY,,"
                     f"{expiry.isoformat()},{expiry.isoformat()},{'' if is_future else f'{strike:.2f}'},"
                     f"{'' if is_future else kind},NAME,0,0,0,{close!r},0,0,0,{close!r},1000,0,{lots:g},"
                     f"0,0,F1,{LOT},,,,,")
    name = f"BhavCopy_NSE_FO_0_0_0_{day:%Y%m%d}_F_0000.csv.zip"
    return write_archive(directory / name, UDIFF_HEADER, lines)


def write_expiry(raw_dir: Path, expiry: dt.date) -> None:
    """Spot 10,000 on expiry day and the day before; boxes close 14 points cheap while taxed, else 1."""
    near, far = (95.0, 190.0) if expiry < dt.date(2019, 9, 1) else (99.0, 199.0)
    write_old_day(raw_dir, expiry - dt.timedelta(days=1), [
        (expiry, "FUT", 0.0, 9_990.0, 9_990.0, 1000.0, 1000.0),
        (expiry, "CE", 9900.0, 110.0, 110.0, 500.0, 1000.0),
        (expiry, "CE", 9800.0, 205.0, 205.0, 500.0, 500.0),
        (expiry, "PE", 10100.0, 112.0, 112.0, 500.0, 1000.0),
        (expiry, "PE", 10200.0, 207.0, 207.0, 500.0, 500.0),
        (expiry, "CE", 10100.0, 15.0, 15.0, 500.0, 1000.0),
        (expiry, "PE", 9900.0, 14.0, 14.0, 500.0, 1000.0)])
    write_old_day(raw_dir, expiry, [
        (expiry, "FUT", 0.0, 10_001.0, 10_000.0, 1000.0, 1000.0),
        (expiry, "CE", 9900.0, near, 0.0, 500.0, 100.0),
        (expiry, "CE", 9800.0, far, 0.0, 200.0, 50.0),
        (expiry, "PE", 10100.0, near + 1.0, 0.0, 400.0, 300.0),
        (expiry, "PE", 10200.0, far + 1.0, 0.0, 100.0, 50.0),
        (expiry, "CE", 10100.0, 0.05, 0.0, 900.0, 1500.0),
        (expiry, "PE", 9900.0, 0.05, 0.0, 900.0, 900.0)])


def write_wedge_day(raw_dir: Path, day: dt.date, gap: float, future: float = 25_000.0) -> None:
    """Three liquid strikes whose future-minus-synthetic gap is `gap` at a zero rate."""
    expiry = day + dt.timedelta(days=20)
    legs: list[UdiffLeg] = [(expiry, "FUT", 0.0, future, 1000.0)]
    for strike in (future - 100.0, future, future + 100.0):
        legs += [(expiry, "CE", strike, 500.0 + future - strike - gap, 600.0),
                 (expiry, "PE", strike, 500.0, 600.0)]
    write_udiff_day(raw_dir, day, legs)


def write_wedge_days(raw_dir: Path) -> None:
    """Five days on each side of the 1 Apr 2026 futures-tax change, the gap twice as wide afterwards."""
    for index in range(5):
        write_wedge_day(raw_dir, dt.date(2026, 3, 23) + dt.timedelta(days=index), -(index + 1.0))
        write_wedge_day(raw_dir, dt.date(2026, 4, 1) + dt.timedelta(days=index), -2.0 * (index + 1.0))


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


# -------------------------------------------------------------------- costs

def test_costs_prints_the_golden_option_sale(capsys: pytest.CaptureFixture[str]) -> None:
    result = run_json(capsys, ["costs", "--date", "2026-11-15", "--instrument", "option", "--side", "sell",
                               "--price", "150", "--quantity", "65", "--brokerage", "20"])

    assert result["stt"] == pytest.approx(14.625)
    assert result["exchange_charge"] == pytest.approx(3.464175)
    assert result["total"] - result["stt"] == pytest.approx(27.699243, abs=1e-5)


def test_costs_prints_the_golden_futures_sale(capsys: pytest.CaptureFixture[str]) -> None:
    result = run_json(capsys, ["costs", "--date", "2026-11-15", "--instrument", "future", "--side", "sell",
                               "--price", "25000", "--quantity", "65", "--brokerage", "20"])

    assert result["stt"] == pytest.approx(812.5)
    assert result["total"] - result["stt"] == pytest.approx(60.6097, abs=1e-3)


@pytest.mark.parametrize(("day", "expected"), [("2019-08-29", 34.13125), ("2019-09-05", 0.00625)])
def test_exercise_tax_flips_with_the_2019_base_change(capsys: pytest.CaptureFixture[str],
                                                      day: str, expected: float) -> None:
    result = run_json(capsys, ["costs", "--date", day, "--instrument", "option", "--side", "exercise",
                               "--quantity", "1", "--settlement", "27305", "--strike", "27300",
                               "--type", "call"])

    assert result["stt"] == pytest.approx(expected)
    assert result["total"] == pytest.approx(expected)


def test_regimes_prints_the_rates_in_force(capsys: pytest.CaptureFixture[str]) -> None:
    result = run_json(capsys, ["regimes", "--date", "2026-11-15"])

    assert result["stt"]["futures_sale"] == pytest.approx(0.0005)
    assert result["stt"]["option_exercise_base"] == "intrinsic"
    assert result["exchange_charge"]["options"] == pytest.approx(0.0003553)


def test_regimes_without_a_date_prints_the_whole_table(capsys: pytest.CaptureFixture[str]) -> None:
    result = run_json(capsys, ["regimes"])

    assert len(result["stt"]) == 5
    assert result["stt"][1]["effective_from"] == "2019-09-01"


@pytest.mark.parametrize("argv", [
    ["costs", "--date", "2010-01-01", "--instrument", "option", "--side", "sell", "--price", "1", "--quantity", "1"],
    ["costs", "--date", "2026-11-15", "--instrument", "option", "--side", "sell", "--quantity", "1"],
    ["costs", "--date", "2026-11-15", "--instrument", "future", "--side", "exercise", "--quantity", "1",
     "--settlement", "100", "--strike", "90", "--type", "call"],
    ["costs", "--date", "2026-11-15", "--instrument", "option", "--side", "exercise", "--quantity", "1"],
])
def test_bad_requests_exit_with_code_two_and_a_message(capsys: pytest.CaptureFixture[str],
                                                       argv: list[str]) -> None:
    code = main(argv)

    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error: ")


# -------------------------------------------------------------------- fetch

class FakeRun:
    """Stands in for the downloader: records what it was asked to do and returns or raises."""

    def __init__(self, outcome: dict[str, int] | Exception) -> None:
        self.outcome = outcome
        self.calls: list[tuple[str, Path, fetch.Plan]] = []

    def __call__(self, kind: str, out_dir: Path, plan: fetch.Plan) -> dict[str, int]:
        self.calls.append((kind, out_dir, plan))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def fetch_argv(out_dir: Path, mode: str = "thursdays", kind: str = "old") -> list[str]:
    return ["fetch", kind, str(out_dir), mode, "2019-08-26", "2019-09-06"]


@pytest.mark.parametrize(("mode", "expected_plan"), [
    ("weekdays", fetch.weekday_plan(dt.date(2019, 8, 26), dt.date(2019, 9, 6))),
    ("thursdays", fetch.thursday_plan(dt.date(2019, 8, 26), dt.date(2019, 9, 6))),
])
def test_fetch_hands_the_plan_for_the_chosen_mode_to_the_downloader_and_prints_the_counts(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
        mode: str, expected_plan: fetch.Plan) -> None:
    fake = FakeRun({"ok": 2, "not_found": 1, "cached": 3})
    monkeypatch.setattr(fetch, "run", fake)

    result = run_json(capsys, fetch_argv(tmp_path, mode, kind="udiff"))

    assert result == {"ok": 2, "not_found": 1, "cached": 3}
    assert fake.calls == [("udiff", tmp_path, expected_plan)]


def test_fetch_prior_thursdays_plans_the_days_before_each_expiry_already_on_disk(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake = FakeRun({"ok": 1})
    monkeypatch.setattr(fetch, "run", fake)
    fetch.local_path("old", dt.date(2019, 8, 29), tmp_path).write_bytes(b"expiry file")

    run_json(capsys, fetch_argv(tmp_path, "prior_thursdays"))

    prior_days = [dt.date(2019, 8, 28), dt.date(2019, 8, 27), dt.date(2019, 8, 26)]
    assert fake.calls == [("old", tmp_path, [prior_days])]


def test_fetch_exits_non_zero_when_any_download_failed_and_still_prints_the_counts(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(fetch, "run", FakeRun({"ok": 4, "error": 1}))

    code = main(fetch_argv(tmp_path))

    captured = capsys.readouterr()
    assert code == 2
    assert json.loads(captured.out) == {"ok": 4, "error": 1}
    assert captured.err.startswith("error: 1 download")
    assert "manifest.jsonl" in captured.err


def test_fetch_exits_non_zero_when_every_download_failed(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(fetch, "run", FakeRun({"error": 2}))

    assert main(fetch_argv(tmp_path)) == 2
    assert json.loads(capsys.readouterr().out) == {"error": 2}


def test_fetch_prints_the_counts_so_far_and_exits_non_zero_when_the_run_is_abandoned(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(fetch, "run", FakeRun(fetch.FetchAborted({"ok": 1, "error": 5}, "http 403")))

    code = main(fetch_argv(tmp_path))

    captured = capsys.readouterr()
    assert code == 2
    assert json.loads(captured.out) == {"ok": 1, "error": 5}
    assert captured.err.startswith("error: ")
    assert "consecutive errors" in captured.err and "http 403" in captured.err


# ------------------------------------------------------------------- test-a

def test_test_a_on_an_empty_folder_fails_cleanly(capsys: pytest.CaptureFixture[str], tmp_path) -> None:
    code = main(["test-a", str(tmp_path)])

    assert code == 2
    assert capsys.readouterr().err.startswith("error: ")


def test_test_a_prints_a_summary_and_writes_the_per_expiry_csv(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    raw_dir, out_dir = tmp_path / "raw", tmp_path / "reports" / "a"
    write_expiry(raw_dir, LAST_TAXED_EXPIRY)
    expected = [{name: str(value) for name, value in row.csv_row().items()}
                for row in run_test_a(raw_dir).rows]

    code = main(["test-a", str(raw_dir), "--out", str(out_dir)])

    lines = capsys.readouterr().out.splitlines()
    header, rows = read_csv(out_dir / "test_a_full.csv")
    assert code == 0
    assert lines[0] == "Test A: 1 index-expiries, event 2019-09-01"
    assert lines[-1] == f"wrote {out_dir / 'test_a_full.csv'}"
    assert header == list(CSV_FIELDS)
    assert rows == expected
    assert (rows[0]["date"], rows[0]["symbol"], rows[0]["box_near"]) == ("2019-08-29", "NIFTY", "")


def test_test_a_summary_shows_the_main_window_welch_t_on_one_line(tmp_path: Path) -> None:
    write_expiry(tmp_path, LAST_TAXED_EXPIRY)
    result = dataclasses.replace(run_test_a(tmp_path), main_window_welch_t=12.3456)

    lines = cli.describe_test_a(result)

    assert [line for line in lines if "Welch t" in line] == [
        "Welch t on box share, 2019-03-01 to 2020-02-29 (before minus after): 12.35"]


# ------------------------------------------------------------------- test-b

def test_test_b_on_a_folder_without_usable_days_fails_cleanly(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code = main(["test-b", str(tmp_path)])

    captured = capsys.readouterr()
    assert code == 2
    assert captured.err.startswith("error: no usable days found")


def test_test_b_prints_both_sides_of_the_event_and_the_welch_t(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    write_wedge_days(tmp_path)

    code = main(["test-b", str(tmp_path), "--rate", "0"])

    lines = capsys.readouterr().out.splitlines()
    assert code == 0
    assert lines == [
        "Test B: futures minus synthetic, points at 25000, annual rate 0.000, event 2026-04-01",
        "before: n=5 p10=-4.60 p20=-4.20 p50=-3.00 p80=-1.80 p90=-1.40 mean=-3.00",
        "after : n=5 p10=-9.20 p20=-8.40 p50=-6.00 p80=-3.60 p90=-2.80 mean=-6.00",
        "Welch t on means (after minus before): -1.90",
    ]
    assert [path.name for path in tmp_path.iterdir() if path.suffix != ".zip"] == []   # no CSV unless asked


def test_test_b_writes_one_csv_line_per_day_with_iso_dates(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    raw_dir, out_dir = tmp_path / "raw", tmp_path / "reports" / "b"
    write_wedge_days(raw_dir)

    code = main(["test-b", str(raw_dir), "--rate", "0", "--out", str(out_dir)])

    header, rows = read_csv(out_dir / "test_b_wedge.csv")
    assert code == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"wrote {out_dir / 'test_b_wedge.csv'}"
    assert header == [field.name for field in dataclasses.fields(WedgeDay)]
    assert len(rows) == 10
    assert (rows[0]["date"], rows[0]["period"], rows[0]["expiry"]) == ("2026-03-23", "pre", "2026-04-12")
    assert (rows[-1]["date"], rows[-1]["period"]) == ("2026-04-05", "post")
    assert [float(row["gap_median_scaled"]) for row in rows[:5]] == [-1.0, -2.0, -3.0, -4.0, -5.0]


def test_write_test_b_csv_matches_the_days_of_the_result(tmp_path: Path) -> None:
    write_wedge_days(tmp_path / "raw")
    result = run_test_b(tmp_path / "raw", 0.0)

    cli.write_test_b_csv(result, tmp_path / "deep" / "folder" / "wedge.csv")

    _, rows = read_csv(tmp_path / "deep" / "folder" / "wedge.csv")
    assert [dt.date.fromisoformat(row["date"]) for row in rows] == [day.date for day in result.days]
    assert [float(row["future"]) for row in rows] == [day.future for day in result.days]
    assert [int(row["n_strikes"]) for row in rows] == [day.n_strikes for day in result.days]


# ------------------------------------------------------------------- export

def test_both_rate_options_share_one_default(tmp_path: Path) -> None:
    parser = cli.build_parser()

    test_b_rate = parser.parse_args(["test-b", str(tmp_path)]).rate
    export_rate = parser.parse_args(["export", "old", "udiff", "web"]).rate

    assert test_b_rate == export_rate == cli.DEFAULT_ANNUAL_RATE == 0.055


def test_export_writes_the_three_snapshots_and_the_regime_table(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    raw_old, raw_udiff, web = tmp_path / "old", tmp_path / "udiff", tmp_path / "web" / "data"
    for offset in range(-39, 41):                  # a full placebo window on each side of the tax change
        write_expiry(raw_old, LAST_TAXED_EXPIRY + offset * WEEK)
    write_wedge_days(raw_udiff)

    code = main(["export", str(raw_old), str(raw_udiff), str(web), "--cache", str(tmp_path / "cache")])

    lines = capsys.readouterr().out.splitlines()
    written = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in web.iterdir()}
    assert code == 0
    assert sorted(written) == ["meta.json", "regimes.json", "test_a.json", "test_b.json"]
    assert [line.split(" (")[0] for line in lines] == [
        f"wrote {web / name}" for name in ("test_a.json", "test_b.json", "meta.json", "regimes.json")]
    assert all(line.endswith(" bytes)") for line in lines)
    headline = written["test_a.json"]["headline"]
    assert (headline["n_pre"], headline["n_post"]) == (40, 40)
    assert written["test_b.json"]["annual_rate"] == 0.055
    assert written["meta.json"]["test_a"]["index_expiries"] == 80
    assert written["meta.json"]["test_b"]["days"] == 10
    assert len(written["regimes.json"]["stt"]) == 5
    assert any((tmp_path / "cache").iterdir())


def test_export_passes_the_rate_option_through_to_test_b(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    raw_old, raw_udiff, web = tmp_path / "old", tmp_path / "udiff", tmp_path / "web"
    for offset in range(-39, 41):
        write_expiry(raw_old, LAST_TAXED_EXPIRY + offset * WEEK)
    write_wedge_days(raw_udiff)

    code = main(["export", str(raw_old), str(raw_udiff), str(web), "--rate", "0"])

    payload = json.loads((web / "test_b.json").read_text(encoding="utf-8"))
    assert code == 0
    assert payload["annual_rate"] == 0
    assert payload["quantiles"]["pre"]["p50"] == -3.0


def test_export_refuses_incomplete_results_and_writes_nothing(
        capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    raw_old, raw_udiff, web = tmp_path / "old", tmp_path / "udiff", tmp_path / "web"
    write_expiry(raw_old, LAST_TAXED_EXPIRY)       # far too few expiries for the placebo test
    write_wedge_days(raw_udiff)

    code = main(["export", str(raw_old), str(raw_udiff), str(web)])

    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert captured.err.startswith("error: cannot export Test A")
    assert not web.exists()
