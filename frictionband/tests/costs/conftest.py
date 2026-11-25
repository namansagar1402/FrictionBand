"""Shared fixtures for the cost-regime tests."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from frictionband.costs import RegimeTable, load_regimes, parse_regimes

COVERAGE_FROM = date(2016, 6, 1)


def _toml_value(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, date):
        return value.isoformat()
    return repr(value)


def dump_toml(data: dict[str, Any]) -> str:
    """Serialise the flat regime layout (scalars plus arrays of tables) as TOML."""
    lines = [f"{key} = {_toml_value(value)}" for key, value in data.items() if not isinstance(value, list)]
    for key, entries in data.items():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            lines.append(f"\n[[{key}]]")
            lines.extend(f"{name} = {_toml_value(value)}" for name, value in entry.items())
    return "\n".join(lines) + "\n"


def _stt_entry(day: date, rate: float, base: str) -> dict[str, Any]:
    return {
        "effective_from": day,
        "option_sale": rate,
        "option_exercise": rate,
        "option_exercise_base": base,
        "futures_sale": rate,
        "status": "unverified",
        "source": "test fixture",
    }


def _segment_entry(day: date, rate: float) -> dict[str, Any]:
    labels = {"status": "unverified", "source": "test fixture"}
    return {"effective_from": day, "futures": rate, "options": rate, **labels}


def _flat_entry(day: date, rate: float) -> dict[str, Any]:
    return {"effective_from": day, "rate": rate, "status": "unverified", "source": "test fixture"}


def make_regime_data(rate: float = 0.001, base: str = "intrinsic") -> dict[str, Any]:
    """A minimal valid regime mapping: one entry per series, all at the same rate."""
    return {
        "schema_version": 1,
        "market": "test market",
        "coverage_from": COVERAGE_FROM,
        "stt": [_stt_entry(COVERAGE_FROM, rate, base)],
        "exchange_charge": [_segment_entry(COVERAGE_FROM, rate)],
        "ipft": [_segment_entry(COVERAGE_FROM, rate)],
        "sebi_fee": [_flat_entry(COVERAGE_FROM, rate)],
        "stamp_duty": [_segment_entry(COVERAGE_FROM, rate)],
        "gst": [_flat_entry(COVERAGE_FROM, rate)],
    }


@pytest.fixture(scope="session")
def table() -> RegimeTable:
    """The repository's real regime table."""
    return load_regimes()


@pytest.fixture
def regime_data() -> dict[str, Any]:
    """A fresh, valid, mutable regime mapping for loader-rejection tests."""
    return make_regime_data()


@pytest.fixture
def zero_table_for() -> Callable[[str], RegimeTable]:
    """Build a table whose every rate is zero, for a chosen exercise base."""

    def build(base: str) -> RegimeTable:
        return parse_regimes(make_regime_data(rate=0.0, base=base))

    return build


@pytest.fixture
def write_regimes(tmp_path: Path) -> Callable[[dict[str, Any]], Path]:
    """Write a regime mapping to a temporary TOML file and return its path."""

    def write(data: dict[str, Any]) -> Path:
        target = tmp_path / "regimes.toml"
        target.write_text(dump_toml(data), encoding="utf-8")
        return target

    return write
