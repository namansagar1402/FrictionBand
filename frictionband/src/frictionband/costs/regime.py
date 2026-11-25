"""Dated cost-regime table for NSE index derivatives.

The table is a set of series (STT, exchange charge, investor-protection levy,
SEBI fee, stamp duty, GST). Each series is a dated list: an entry applies from
its ``effective_from`` date until the day before the next entry of that series.
All rates are fractions of the stated base (0.0005 = 0.05%).
"""

from __future__ import annotations

import math
import os
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, fields
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
REGIMES_ENV_VAR = "FRICTIONBAND_REGIMES"
EXERCISE_BASE_SETTLEMENT = "settlement"
EXERCISE_BASE_INTRINSIC = "intrinsic"
EXERCISE_BASES = frozenset({EXERCISE_BASE_SETTLEMENT, EXERCISE_BASE_INTRINSIC})
STATUSES = frozenset({"verified", "secondary", "unverified"})
SERIES_NAMES = ("stt", "exchange_charge", "ipft", "sebi_fee", "stamp_duty", "gst")

_HEADER_KEYS = ("schema_version", "market", "coverage_from")
_DATE_FIELD = "effective_from"
_TEXT_FIELDS = frozenset({"status", "source", "option_exercise_base"})


@dataclass(frozen=True)
class SttRegime:
    """Securities Transaction Tax rates in force from ``effective_from``."""

    effective_from: date
    option_sale: float
    option_exercise: float
    option_exercise_base: str
    futures_sale: float
    status: str
    source: str


@dataclass(frozen=True)
class SegmentRegime:
    """A charge with separate futures (on value) and options (on premium) rates."""

    effective_from: date
    futures: float
    options: float
    status: str
    source: str


@dataclass(frozen=True)
class FlatRegime:
    """A charge with a single rate for both segments."""

    effective_from: date
    rate: float
    status: str
    source: str


RegimeEntry = SttRegime | SegmentRegime | FlatRegime

_SERIES_TYPES: dict[str, type] = {
    "stt": SttRegime,
    "exchange_charge": SegmentRegime,
    "ipft": SegmentRegime,
    "sebi_fee": FlatRegime,
    "stamp_duty": SegmentRegime,
    "gst": FlatRegime,
}


@dataclass(frozen=True)
class RegimeSnapshot:
    """Every rate in force on one day, each with its source and status."""

    on: date
    stt: SttRegime
    exchange_charge: SegmentRegime
    ipft: SegmentRegime
    sebi_fee: FlatRegime
    stamp_duty: SegmentRegime
    gst: FlatRegime

    def effective_dates(self) -> dict[str, date]:
        """The ``effective_from`` date of the entry used for each series."""
        return {name: getattr(self, name).effective_from for name in SERIES_NAMES}


@dataclass(frozen=True)
class RegimeTable:
    """The full dated table. Validated on construction."""

    schema_version: int
    market: str
    coverage_from: date
    stt: tuple[SttRegime, ...]
    exchange_charge: tuple[SegmentRegime, ...]
    ipft: tuple[SegmentRegime, ...]
    sebi_fee: tuple[FlatRegime, ...]
    stamp_duty: tuple[SegmentRegime, ...]
    gst: tuple[FlatRegime, ...]

    def __post_init__(self) -> None:
        _validate_table(self)

    def series(self, name: str) -> tuple[RegimeEntry, ...]:
        """The dated entries of one series, oldest first."""
        if name not in SERIES_NAMES:
            raise ValueError(f"unknown series {name!r}; expected one of {', '.join(SERIES_NAMES)}")
        return getattr(self, name)

    def at(self, day: date) -> RegimeSnapshot:
        """All rates in force on ``day``. ValueError before ``coverage_from``."""
        if isinstance(day, datetime):
            day = day.date()
        if not isinstance(day, date):
            raise TypeError(f"day must be a datetime.date, got {type(day).__name__}")
        if day < self.coverage_from:
            raise ValueError(
                f"{day.isoformat()} is before the table's coverage_from {self.coverage_from.isoformat()}"
            )
        entries = {name: _in_force(self.series(name), day) for name in SERIES_NAMES}
        return RegimeSnapshot(on=day, **entries)

    def change_dates(self) -> list[date]:
        """Sorted distinct dates after ``coverage_from`` on which any series changes."""
        days = {entry.effective_from for name in SERIES_NAMES for entry in self.series(name)}
        return sorted(days - {self.coverage_from})


# ------------------------------------------------------------------ loading


def default_regimes_path() -> Path:
    """``$FRICTIONBAND_REGIMES`` if set, else the repository's config/regimes.toml."""
    override = os.environ.get(REGIMES_ENV_VAR)
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[3] / "config" / "regimes.toml"


def load_regimes(path: Path | None = None) -> RegimeTable:
    """Read and validate a regime table. ``path`` defaults to ``default_regimes_path()``."""
    target = Path(path) if path is not None else default_regimes_path()
    try:
        with target.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"regime table not found at {target}; pass a path or set {REGIMES_ENV_VAR}"
        ) from exc
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{target}: not valid TOML: {exc}") from exc
    try:
        return parse_regimes(data)
    except ValueError as exc:
        raise ValueError(f"{target}: {exc}") from exc


def default_table() -> RegimeTable:
    """The default table, read once per path and reused for the life of the process."""
    return _cached_table(str(default_regimes_path()))


@lru_cache(maxsize=4)
def _cached_table(path: str) -> RegimeTable:
    return load_regimes(Path(path))


def parse_regimes(data: Mapping[str, Any]) -> RegimeTable:
    """Build a validated table from an already-parsed mapping (the TOML layout)."""
    if not isinstance(data, Mapping):
        raise ValueError(f"regime table must be a mapping, got {type(data).__name__}")
    if "schema_version" in data:
        _check_schema_version(data["schema_version"])
    _check_keys("regime table", data.keys(), (*_HEADER_KEYS, *SERIES_NAMES))
    series = {name: _parse_series(name, data[name]) for name in SERIES_NAMES}
    return RegimeTable(
        schema_version=data["schema_version"],
        market=data["market"],
        coverage_from=data["coverage_from"],
        **series,
    )


def regimes_as_json(table: RegimeTable) -> dict[str, Any]:
    """A JSON-serialisable copy of the table: ISO dates, same keys as the TOML."""
    exported: dict[str, Any] = {
        "schema_version": table.schema_version,
        "market": table.market,
        "coverage_from": table.coverage_from.isoformat(),
    }
    for name in SERIES_NAMES:
        exported[name] = [_entry_as_json(entry) for entry in table.series(name)]
    return exported


def _entry_as_json(entry: RegimeEntry) -> dict[str, Any]:
    values = {field.name: getattr(entry, field.name) for field in fields(entry)}
    return {**values, _DATE_FIELD: entry.effective_from.isoformat()}


# ------------------------------------------------------------------ parsing


def _label(series: str, index: int) -> str:
    return f"{series}[{index}]"


def _check_keys(label: str, present: Iterable[str], expected: Iterable[str]) -> None:
    present_keys, expected_keys = list(present), list(expected)
    unknown = sorted(set(present_keys) - set(expected_keys))
    if unknown:
        raise ValueError(f"{label}: unknown key(s) {', '.join(unknown)}; allowed: {', '.join(expected_keys)}")
    missing = [key for key in expected_keys if key not in present_keys]
    if missing:
        raise ValueError(f"{label}: missing key(s) {', '.join(missing)}")


def _parse_series(series: str, raw: object) -> tuple[RegimeEntry, ...]:
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"{series}: expected an array of tables, got {type(raw).__name__}")
    return tuple(_parse_entry(series, index, item) for index, item in enumerate(raw))


def _parse_entry(series: str, index: int, raw: object) -> RegimeEntry:
    label = _label(series, index)
    if not isinstance(raw, Mapping):
        raise ValueError(f"{label}: expected a table, got {type(raw).__name__}")
    entry_type = _SERIES_TYPES[series]
    names = [field.name for field in fields(entry_type)]
    _check_keys(label, raw.keys(), names)
    return entry_type(**{name: _widen_int(name, raw[name]) for name in names})


def _widen_int(name: str, value: object) -> object:
    """TOML writes ``0`` as an integer; store rate fields as floats."""
    is_rate = name != _DATE_FIELD and name not in _TEXT_FIELDS
    if is_rate and isinstance(value, int) and not isinstance(value, bool):
        return float(value)
    return value


# --------------------------------------------------------------- validation


def _is_plain_date(value: object) -> bool:
    return isinstance(value, date) and not isinstance(value, datetime)


def _check_schema_version(version: object) -> None:
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {SCHEMA_VERSION}, got {version!r}")


def _validate_table(table: RegimeTable) -> None:
    _check_schema_version(table.schema_version)
    if not isinstance(table.market, str) or not table.market:
        raise ValueError(f"market must be a non-empty string, got {table.market!r}")
    if not _is_plain_date(table.coverage_from):
        raise ValueError(f"coverage_from must be a date, got {table.coverage_from!r}")
    for name in SERIES_NAMES:
        _validate_series(name, getattr(table, name), table.coverage_from)


def _validate_series(series: str, entries: object, coverage_from: date) -> None:
    if not isinstance(entries, tuple):
        raise ValueError(f"{series}: expected a tuple of entries, got {type(entries).__name__}")
    if not entries:
        raise ValueError(f"{series}: series is empty; at least one dated entry is required")
    for index, entry in enumerate(entries):
        _validate_entry(series, index, entry)
    first = entries[0].effective_from
    if first != coverage_from:
        raise ValueError(
            f"{_label(series, 0)}: effective_from {first.isoformat()} must equal "
            f"coverage_from {coverage_from.isoformat()}"
        )
    for index in range(1, len(entries)):
        previous, current = entries[index - 1].effective_from, entries[index].effective_from
        if current <= previous:
            raise ValueError(
                f"{_label(series, index)}: effective_from {current.isoformat()} is not after the previous "
                f"entry's {previous.isoformat()}; dates must be strictly increasing"
            )


def _validate_entry(series: str, index: int, entry: object) -> None:
    label = _label(series, index)
    expected_type = _SERIES_TYPES[series]
    if not isinstance(entry, expected_type):
        raise ValueError(f"{label}: expected {expected_type.__name__}, got {type(entry).__name__}")
    if not _is_plain_date(entry.effective_from):
        raise ValueError(f"{label}: effective_from must be a date, got {entry.effective_from!r}")
    label = f"{label} (effective_from {entry.effective_from.isoformat()})"
    for field in fields(expected_type):
        value = getattr(entry, field.name)
        if field.name in _TEXT_FIELDS:
            _validate_text(label, field.name, value)
        elif field.name != _DATE_FIELD:
            _validate_rate(label, field.name, value)


def _validate_text(label: str, name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label}: {name} must be a non-empty string, got {value!r}")
    if name == "option_exercise_base" and value not in EXERCISE_BASES:
        raise ValueError(f"{label}: {name} must be one of {sorted(EXERCISE_BASES)}, got {value!r}")
    if name == "status" and value not in STATUSES:
        raise ValueError(f"{label}: status must be one of {sorted(STATUSES)}, got {value!r}")


def _validate_rate(label: str, name: str, value: object) -> None:
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not math.isfinite(value) or not 0 <= value < 1:
        raise ValueError(f"{label}: {name} must be a number in [0, 1), got {value!r}")


def _in_force(entries: tuple[RegimeEntry, ...], day: date) -> RegimeEntry:
    """The last entry whose ``effective_from`` is on or before ``day``."""
    chosen = entries[0]
    for entry in entries:
        if entry.effective_from > day:
            break
        chosen = entry
    return chosen
