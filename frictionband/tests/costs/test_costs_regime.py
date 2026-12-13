"""Loader, validation and lookup tests for the dated regime table."""

from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
import tomllib
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest

from frictionband.costs import (
    RegimeTable,
    default_regimes_path,
    load_regimes,
    parse_regimes,
    regimes_as_json,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SERIES = ("stt", "exchange_charge", "ipft", "sebi_fee", "stamp_duty", "gst")
WriteRegimes = Callable[[dict[str, Any]], Path]


def _later_entry(data: dict[str, Any], series: str, day: date) -> dict[str, Any]:
    return {**data[series][0], "effective_from": day}


# ------------------------------------------------------------------ loading


def test_default_path_points_at_repo_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FRICTIONBAND_REGIMES", raising=False)

    path = default_regimes_path()

    assert path == REPO_ROOT / "config" / "regimes.toml"
    assert path.is_file()


def test_load_regimes_reads_repo_table(table: RegimeTable) -> None:
    assert table.schema_version == 1
    assert table.market == "NSE index derivatives"
    assert table.coverage_from == date(2016, 6, 1)
    assert [entry.effective_from for entry in table.stt] == [
        date(2016, 6, 1),
        date(2019, 9, 1),
        date(2023, 4, 1),
        date(2024, 10, 1),
        date(2026, 4, 1),
    ]


def test_load_regimes_honours_env_override(
    monkeypatch: pytest.MonkeyPatch, regime_data: dict[str, Any], write_regimes: WriteRegimes
) -> None:
    regime_data["market"] = "override market"
    monkeypatch.setenv("FRICTIONBAND_REGIMES", str(write_regimes(regime_data)))

    loaded = load_regimes()

    assert loaded.market == "override market"


def test_explicit_path_wins_over_env_override(
    monkeypatch: pytest.MonkeyPatch, regime_data: dict[str, Any], write_regimes: WriteRegimes, tmp_path: Path
) -> None:
    monkeypatch.setenv("FRICTIONBAND_REGIMES", str(tmp_path / "does-not-exist.toml"))

    loaded = load_regimes(write_regimes(regime_data))

    assert loaded.market == "test market"


def test_load_regimes_reports_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "absent.toml"

    with pytest.raises(FileNotFoundError, match="FRICTIONBAND_REGIMES"):
        load_regimes(missing)


def test_load_regimes_reports_malformed_toml(tmp_path: Path) -> None:
    broken = tmp_path / "broken.toml"
    broken.write_text("schema_version = = 1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="not valid TOML"):
        load_regimes(broken)


def test_dataclasses_are_frozen(table: RegimeTable) -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        table.market = "changed"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        table.stt[0].option_sale = 0.5  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        table.at(date(2020, 1, 1)).on = date(2021, 1, 1)  # type: ignore[misc]


def test_package_imports_in_isolated_mode() -> None:
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]); "
        "import frictionband.costs as c; import datetime; "
        "print(c.load_regimes().at(datetime.date(2026, 11, 15)).stt.option_sale)"
    )

    result = subprocess.run(
        [sys.executable, "-I", "-c", code, str(REPO_ROOT / "src")],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.0015"


# ------------------------------------------------------------------- lookup


@pytest.mark.parametrize(
    ("day", "base", "option_sale", "futures_sale", "option_exercise"),
    [
        (date(2016, 6, 1), "settlement", 0.0005, 0.0001, 0.00125),
        (date(2019, 8, 31), "settlement", 0.0005, 0.0001, 0.00125),
        (date(2019, 9, 1), "intrinsic", 0.0005, 0.0001, 0.00125),
        (date(2024, 9, 30), "intrinsic", 0.000625, 0.000125, 0.00125),
        (date(2024, 10, 1), "intrinsic", 0.001, 0.0002, 0.00125),
        (date(2026, 3, 31), "intrinsic", 0.001, 0.0002, 0.00125),
        (date(2026, 4, 1), "intrinsic", 0.0015, 0.0005, 0.0015),
    ],
)
def test_at_returns_stt_in_force_on_boundary_days(
    table: RegimeTable, day: date, base: str, option_sale: float, futures_sale: float, option_exercise: float
) -> None:
    snapshot = table.at(day)

    assert snapshot.on == day
    assert snapshot.stt.option_exercise_base == base
    assert snapshot.stt.option_sale == option_sale
    assert snapshot.stt.futures_sale == futures_sale
    assert snapshot.stt.option_exercise == option_exercise


def test_at_switches_exchange_charge_on_first_of_march_2026(table: RegimeTable) -> None:
    before = table.at(date(2026, 2, 28))
    after = table.at(date(2026, 3, 1))

    assert (before.exchange_charge.futures, before.exchange_charge.options) == (0.0000173, 0.0003503)
    assert (after.exchange_charge.futures, after.exchange_charge.options) == (0.0000183, 0.0003553)
    assert before.ipft.options == 0.000005
    assert after.ipft.options == 0.000000001


def test_at_switches_stamp_duty_on_first_of_july_2020(table: RegimeTable) -> None:
    before = table.at(date(2020, 6, 30))
    after = table.at(date(2020, 7, 1))

    assert (before.stamp_duty.futures, before.stamp_duty.options) == (0.0, 0.0)
    assert (after.stamp_duty.futures, after.stamp_duty.options) == (0.00002, 0.00003)


@pytest.mark.parametrize(
    ("day", "status", "source_fragment"),
    [
        (date(2016, 6, 1), "secondary", "FATAX/32385"),
        (date(2019, 9, 1), "verified", "FATAX/41919"),
        (date(2023, 4, 1), "verified", "FATAX/56235"),
        (date(2024, 10, 1), "verified", "FATAX/63809"),
        (date(2026, 4, 1), "verified", "FATAX/73524"),
    ],
)
def test_stt_rows_read_in_primary_circulars_are_flagged_verified(
    table: RegimeTable, day: date, status: str, source_fragment: str
) -> None:
    stt = table.at(day).stt

    assert stt.status == status
    assert source_fragment in stt.source


def test_snapshot_carries_source_status_and_effective_dates(table: RegimeTable) -> None:
    snapshot = table.at(date(2026, 11, 15))

    assert snapshot.stt.status == "verified"
    assert "FATAX/73524" in snapshot.stt.source
    assert snapshot.gst.rate == 0.18
    assert snapshot.sebi_fee.rate == 0.000001
    assert snapshot.effective_dates() == {
        "stt": date(2026, 4, 1),
        "exchange_charge": date(2026, 3, 1),
        "ipft": date(2026, 3, 1),
        "sebi_fee": date(2019, 6, 1),
        "stamp_duty": date(2020, 7, 1),
        "gst": date(2017, 7, 1),
    }


def test_at_accepts_datetime_by_using_its_date(table: RegimeTable) -> None:
    snapshot = table.at(datetime(2019, 8, 31, 23, 59))

    assert snapshot.on == date(2019, 8, 31)
    assert snapshot.stt.option_exercise_base == "settlement"


def test_at_rejects_day_before_coverage(table: RegimeTable) -> None:
    with pytest.raises(ValueError, match="2016-06-01"):
        table.at(date(2016, 5, 31))


def test_at_rejects_non_date(table: RegimeTable) -> None:
    with pytest.raises(TypeError, match="date"):
        table.at("2020-01-01")  # type: ignore[arg-type]


def test_change_dates_are_sorted_unique_and_exclude_coverage_start(table: RegimeTable) -> None:
    changes = table.change_dates()

    assert changes == sorted(set(changes))
    assert table.coverage_from not in changes
    assert changes == [
        date(2017, 7, 1),
        date(2019, 6, 1),
        date(2019, 9, 1),
        date(2020, 7, 1),
        date(2021, 1, 1),
        date(2023, 4, 1),
        date(2024, 4, 1),
        date(2024, 10, 1),
        date(2026, 3, 1),
        date(2026, 4, 1),
    ]


def test_every_change_date_alters_the_snapshot(table: RegimeTable) -> None:
    for day in table.change_dates():
        previous = date.fromordinal(day.toordinal() - 1)

        assert table.at(day).effective_dates() != table.at(previous).effective_dates()


# --------------------------------------------------------------------- JSON


def test_regimes_as_json_mirrors_the_toml(table: RegimeTable) -> None:
    with default_regimes_path().open("rb") as handle:
        raw = tomllib.load(handle)

    exported = regimes_as_json(table)
    round_tripped = json.loads(json.dumps(exported))

    assert round_tripped == exported
    assert list(exported) == list(raw)
    assert exported["coverage_from"] == "2016-06-01"
    for name in SERIES:
        assert len(exported[name]) == len(raw[name])
        for exported_entry, raw_entry in zip(exported[name], raw[name], strict=True):
            expected = {**raw_entry, "effective_from": raw_entry["effective_from"].isoformat()}
            assert exported_entry == expected


# --------------------------------------------------------------- validation


def test_loader_rejects_out_of_order_dates(regime_data: dict[str, Any], write_regimes: WriteRegimes) -> None:
    regime_data["sebi_fee"].append(_later_entry(regime_data, "sebi_fee", date(2020, 1, 1)))
    regime_data["sebi_fee"].append(_later_entry(regime_data, "sebi_fee", date(2019, 1, 1)))

    with pytest.raises(ValueError, match=r"sebi_fee\[2\].*strictly increasing"):
        load_regimes(write_regimes(regime_data))


def test_loader_rejects_duplicate_dates(regime_data: dict[str, Any]) -> None:
    regime_data["gst"].append(_later_entry(regime_data, "gst", date(2016, 6, 1)))

    with pytest.raises(ValueError, match=r"gst\[1\].*strictly increasing"):
        parse_regimes(regime_data)


def test_loader_rejects_unknown_entry_key(regime_data: dict[str, Any], write_regimes: WriteRegimes) -> None:
    regime_data["exchange_charge"][0]["currency"] = 0.5

    with pytest.raises(ValueError, match=r"exchange_charge\[0\].*unknown key.*currency"):
        load_regimes(write_regimes(regime_data))


def test_loader_rejects_unknown_top_level_key(
    regime_data: dict[str, Any], write_regimes: WriteRegimes
) -> None:
    regime_data["clearing_fee"] = [{"effective_from": date(2016, 6, 1), "rate": 0.1}]

    with pytest.raises(ValueError, match="unknown key.*clearing_fee"):
        load_regimes(write_regimes(regime_data))


def test_loader_rejects_first_date_differing_from_coverage_from(
    regime_data: dict[str, Any], write_regimes: WriteRegimes
) -> None:
    regime_data["stamp_duty"][0]["effective_from"] = date(2016, 7, 1)

    with pytest.raises(ValueError, match=r"stamp_duty\[0\].*coverage_from"):
        load_regimes(write_regimes(regime_data))


def test_loader_names_the_file_in_validation_errors(
    regime_data: dict[str, Any], write_regimes: WriteRegimes
) -> None:
    regime_data["schema_version"] = 2
    path = write_regimes(regime_data)

    with pytest.raises(ValueError, match="regimes.toml.*schema_version"):
        load_regimes(path)


@pytest.mark.parametrize("version", [0, 2, "1", True])
def test_parse_rejects_wrong_schema_version(regime_data: dict[str, Any], version: object) -> None:
    regime_data["schema_version"] = version

    with pytest.raises(ValueError, match="schema_version"):
        parse_regimes(regime_data)


@pytest.mark.parametrize("series", SERIES)
def test_parse_rejects_empty_series(regime_data: dict[str, Any], series: str) -> None:
    regime_data[series] = []

    with pytest.raises(ValueError, match=f"{series}.*empty"):
        parse_regimes(regime_data)


@pytest.mark.parametrize("series", SERIES)
def test_parse_rejects_missing_series(regime_data: dict[str, Any], series: str) -> None:
    del regime_data[series]

    with pytest.raises(ValueError, match=f"missing key.*{series}"):
        parse_regimes(regime_data)


def test_parse_rejects_missing_entry_key(regime_data: dict[str, Any]) -> None:
    del regime_data["stt"][0]["futures_sale"]

    with pytest.raises(ValueError, match=r"stt\[0\].*missing key.*futures_sale"):
        parse_regimes(regime_data)


@pytest.mark.parametrize("bad_rate", [-0.0001, 1.0, 1.5, float("nan"), float("inf"), "0.1", True])
def test_parse_rejects_rate_outside_unit_interval(regime_data: dict[str, Any], bad_rate: object) -> None:
    regime_data["ipft"][0]["options"] = bad_rate

    with pytest.raises(ValueError, match=r"ipft\[0\].*options"):
        parse_regimes(regime_data)


def test_parse_accepts_integer_zero_rate(regime_data: dict[str, Any]) -> None:
    regime_data["stamp_duty"][0]["futures"] = 0

    parsed = parse_regimes(regime_data)

    assert parsed.stamp_duty[0].futures == 0.0
    assert isinstance(parsed.stamp_duty[0].futures, float)


def test_parse_rejects_unknown_exercise_base(regime_data: dict[str, Any]) -> None:
    regime_data["stt"][0]["option_exercise_base"] = "notional"

    with pytest.raises(ValueError, match=r"stt\[0\].*option_exercise_base.*notional"):
        parse_regimes(regime_data)


def test_parse_rejects_unknown_status(regime_data: dict[str, Any]) -> None:
    regime_data["gst"][0]["status"] = "guessed"

    with pytest.raises(ValueError, match=r"gst\[0\].*status.*guessed"):
        parse_regimes(regime_data)


def test_parse_rejects_non_date_effective_from(regime_data: dict[str, Any]) -> None:
    regime_data["gst"][0]["effective_from"] = "2016-06-01"

    with pytest.raises(ValueError, match=r"gst\[0\].*effective_from"):
        parse_regimes(regime_data)


def test_parse_rejects_series_that_is_not_a_list(regime_data: dict[str, Any]) -> None:
    regime_data["gst"] = {"effective_from": date(2016, 6, 1), "rate": 0.18}

    with pytest.raises(ValueError, match="gst.*array of tables"):
        parse_regimes(regime_data)


def test_directly_constructed_table_is_validated(table: RegimeTable) -> None:
    with pytest.raises(ValueError, match="stt.*empty"):
        dataclasses.replace(table, stt=())
