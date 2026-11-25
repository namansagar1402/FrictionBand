"""The website's JSON snapshots: exact keys and nesting, rounding, and nulls."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest

from frictionband.costs import parity_bounds
from frictionband.export import REPRESENTATIVE_PREMIUM, write_snapshots
from frictionband.study.placebo import PlaceboResult, PlaceboShift
from frictionband.study.test_a import ExpiryRow, GroupSummary, Headline, TestAResult
from frictionband.study.test_b import TestBResult, WedgeDay, WedgeSummary

WEB_DATA = Path(__file__).resolve().parents[1] / "web" / "public" / "data"

PLACEBO_KEYS = {"actual": None, "p_value": None, "n_placebos": None, "independent_windows": None,
                "largest_placebo": None, "largest_placebo_date": None, "shifts": [{"d": None, "v": None}]}
QUANTILE_KEYS = {"n": None, "mean": None, "p10": None, "p20": None, "p50": None, "p80": None, "p90": None}
BOUND_KEYS = {"pre": None, "post": None}
EXPECTED_SHAPES: dict[str, Any] = {
    "test_a.json": {
        "event": None, "opt_out_start": None, "old_rate": None,
        "regime_labels": {"1": None, "2": None, "3": None},
        "headline": {"n_pre": None, "n_post": None, "mean_share_pre": None, "median_share_pre": None,
                     "mean_share_post": None, "median_share_post": None, "share_positive_pre": None},
        "groups": [{"regime": None, "regime_label": None, "symbol": None, "n": None, "mean_share": None,
                    "median_share": None, "share_positive": None, "mean_box": None, "median_box": None,
                    "oi_itm_mean": None, "oi_otm_mean": None}],
        "placebo": {"window": None, "box_share": PLACEBO_KEYS, "oi_log_gap": PLACEBO_KEYS},
        "expiries": [{"d": None, "s": None, "regime": None, "spot": None, "two_taxes": None, "box": None,
                      "share": None, "oi_itm": None, "oi_otm": None}],
    },
    "test_b.json": {
        "event": None, "reference_level": None, "annual_rate": None,
        "bounds_long_side_untaxed": BOUND_KEYS, "bounds_long_side_taxed": BOUND_KEYS,
        "quantiles": {"pre": QUANTILE_KEYS, "post": QUANTILE_KEYS},
        "shift": {"p20": None, "p50": None, "p80": None},
        "days": [{"d": None, "period": None, "expiry": None, "dte": None, "gap": None, "iqr": None,
                  "fut_units": None, "opt_units": None}],
    },
    "meta.json": {
        "generated": None, "source": None,
        "test_a": {"from": None, "to": None, "index_expiries": None},
        "test_b": {"from": None, "to": None, "days": None},
        "notice": None,
    },
}


def shape(value: Any) -> Any:
    """Keys in order and nesting only; a list is described by its first element."""
    if isinstance(value, dict):
        return {key: shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [shape(value[0])] if value and isinstance(value[0], (dict, list)) else None
    return None


def key_order(value: Any) -> Any:
    if isinstance(value, dict):
        return [(key, key_order(item)) for key, item in value.items()]
    if isinstance(value, list):
        return [key_order(item) for item in value]
    return None


def placebo(actual: float) -> PlaceboResult:
    shifts = (PlaceboShift(dt.date(2018, 1, 4), 0.012345), PlaceboShift(dt.date(2021, 4, 8), -0.100649))
    return PlaceboResult(actual=actual, p_value=1 / 3, n_placebos=2, independent_windows=2,
                         largest_placebo=-0.100649, largest_placebo_date=dt.date(2021, 4, 8),
                         shifts=shifts, window=20)


def sample_test_a() -> TestAResult:
    rows = (
        ExpiryRow(dt.date(2019, 8, 29), "NIFTY", "2 taxed, opt-out", "pre", 10948.1, "expiring_future", 27.37,
                  14.0, 0.5115, None, None, None, None, 0.1667, 1.2, -1.9741),
        ExpiryRow(dt.date(2019, 9, 5), "BANKNIFTY", "3 intrinsic", "post", 27001.55, "implied", 67.5,
                  1.25, 0.0185, 0.4, 0.0059, None, None, None, None, None),
    )
    groups = (
        GroupSummary(2, "Taxed on contract value, opt-out available", "NIFTY", 1, 0.51154, 0.51154, 1.0,
                     14.004, 14.004, 0.16671, 1.20004),
        GroupSummary(3, "Taxed on intrinsic value", "BANKNIFTY", 1, 0.0185, 0.0185, 1.0, 1.25, 1.25, None,
                     None),
    )
    headline = Headline(n_pre=1, n_post=1, mean_share_pre=0.51154, median_share_pre=0.51154,
                        mean_share_post=0.0185, median_share_post=0.0185, share_positive_pre=1.0)
    return TestAResult(rows=rows, headline=headline, groups=groups, box_share_placebo=placebo(0.494849),
                       oi_log_gap_placebo=placebo(-1.62204), main_window_welch_t=12.5)


def sample_test_b() -> TestBResult:
    days = (
        WedgeDay(dt.date(2026, 3, 30), "pre", dt.date(2026, 4, 28), 29, 25010.5, 10, -5.44, 2.24,
                 5224945.0, 10168336140.0, 15185525.0),
        WedgeDay(dt.date(2026, 4, 1), "post", dt.date(2026, 4, 28), 27, 24990.0, 9, -8.83, 3.78,
                 5447230.0, 21471920465.0, 15790000.0),
    )
    pre = WedgeSummary(n=1, mean=-5.444, p10=-7.816, p20=-7.141, p50=-4.994, p80=-2.853, p90=-1.4)
    post = WedgeSummary(n=1, mean=-8.96, p10=-17.52, p20=-14.586, p50=-8.32, p80=-2.75, p90=-0.67)
    return TestBResult(days=days, pre=pre, post=post, welch_t=-3.1, annual_rate=0.055)


def written(tmp_path: Path) -> dict[str, Any]:
    paths = write_snapshots(sample_test_a(), sample_test_b(), tmp_path, generated=dt.date(2026, 11, 25))
    return {path.name: json.loads(path.read_text(encoding="utf-8")) for path in paths}


def test_write_snapshots_writes_exactly_the_three_files_it_owns(tmp_path: Path) -> None:
    out_dir = tmp_path / "nested" / "data"

    paths = write_snapshots(sample_test_a(), sample_test_b(), out_dir)

    assert [path.name for path in paths] == ["test_a.json", "test_b.json", "meta.json"]
    assert sorted(path.name for path in out_dir.iterdir()) == ["meta.json", "test_a.json", "test_b.json"]


@pytest.mark.parametrize("name", sorted(EXPECTED_SHAPES))
def test_snapshot_has_exactly_the_contract_keys_and_nesting(tmp_path: Path, name: str) -> None:
    payload = written(tmp_path)[name]

    assert shape(payload) == EXPECTED_SHAPES[name]
    assert key_order(shape(payload)) == key_order(EXPECTED_SHAPES[name])


@pytest.mark.parametrize("name", sorted(EXPECTED_SHAPES))
def test_snapshot_shape_matches_the_file_the_website_already_ships(tmp_path: Path, name: str) -> None:
    reference = WEB_DATA / name
    if not reference.exists():
        pytest.skip(f"{reference} is not present")
    shipped = json.loads(reference.read_text(encoding="utf-8"))

    payload = written(tmp_path)[name]

    assert key_order(shape(payload)) == key_order(shape(shipped))


def test_test_a_snapshot_rounds_statistics_and_keeps_missing_values_as_null(tmp_path: Path) -> None:
    payload = written(tmp_path)["test_a.json"]

    assert payload["event"] == "2019-09-01"
    assert payload["opt_out_start"] == "2017-08-31"
    assert payload["old_rate"] == 0.00125
    assert payload["regime_labels"]["3"] == "Taxed on intrinsic value"
    assert payload["headline"]["mean_share_pre"] == 0.5115
    assert payload["groups"][0] == {
        "regime": 2, "regime_label": "Taxed on contract value, opt-out available", "symbol": "NIFTY", "n": 1,
        "mean_share": 0.5115, "median_share": 0.5115, "share_positive": 1.0, "mean_box": 14.0,
        "median_box": 14.0, "oi_itm_mean": 0.1667, "oi_otm_mean": 1.2}
    assert payload["groups"][1]["oi_itm_mean"] is None
    assert payload["placebo"]["window"] == 20
    assert payload["placebo"]["box_share"]["actual"] == 0.4948
    assert payload["placebo"]["box_share"]["p_value"] == 0.3333
    assert payload["placebo"]["oi_log_gap"]["largest_placebo_date"] == "2021-04-08"
    assert payload["placebo"]["box_share"]["shifts"] == [{"d": "2018-01-04", "v": 0.0123},
                                                         {"d": "2021-04-08", "v": -0.1006}]
    assert payload["expiries"][0] == {"d": "2019-08-29", "s": "NIFTY", "regime": 2, "spot": 10948.1,
                                      "two_taxes": 27.37, "box": 14.0, "share": 0.5115, "oi_itm": 0.1667,
                                      "oi_otm": 1.2}
    assert payload["expiries"][1]["oi_otm"] is None
    assert payload["expiries"][1]["regime"] == 3


def test_test_b_snapshot_rounds_quantiles_and_takes_shift_from_the_rounded_values(tmp_path: Path) -> None:
    payload = written(tmp_path)["test_b.json"]

    assert payload["event"] == "2026-04-01"
    assert payload["reference_level"] == 25000
    assert payload["annual_rate"] == 0.055
    assert payload["quantiles"]["pre"] == {"n": 1, "mean": -5.44, "p10": -7.82, "p20": -7.14, "p50": -4.99,
                                           "p80": -2.85, "p90": -1.4}
    assert payload["shift"] == {"p20": -7.45, "p50": -3.33, "p80": 0.1}
    assert payload["days"][1] == {"d": "2026-04-01", "period": "post", "expiry": "2026-04-28", "dte": 27,
                                  "gap": -8.83, "iqr": 3.78, "fut_units": 5447230.0,
                                  "opt_units": 21471920465.0}


def test_test_b_bounds_are_the_cost_engine_band_on_the_last_old_day_and_the_first_new_day(
        tmp_path: Path) -> None:
    payload = written(tmp_path)["test_b.json"]

    assert REPRESENTATIVE_PREMIUM == 400.0
    for key, exit_taxed in (("bounds_long_side_untaxed", False), ("bounds_long_side_taxed", True)):
        for period, day in (("pre", dt.date(2026, 3, 31)), ("post", dt.date(2026, 4, 1))):
            low, high = parity_bounds(day, future=25_000.0, strike=25_000.0, call=400.0, put=400.0,
                                      long_future_exit_taxed=exit_taxed)
            assert payload[key][period] == [round(low, 1), round(high, 1)]


def test_test_b_bounds_match_a_leg_by_leg_sum_of_the_rates_in_the_regime_table(tmp_path: Path) -> None:
    """Rates per unit of turnover, read off config/regimes.toml for 31 Mar 2026 and 1 Apr 2026."""
    level, premium = 25_000.0, 400.0
    fees_future, fees_option = 0.0000183 + 0.000001 + 0.000000001, 0.0003553 + 0.000001 + 0.000000001
    stamp_future, stamp_option = 0.00002, 0.00003
    option_legs = (2 * fees_option + stamp_option) * premium       # one option sold, one bought
    expected = {}
    for period, option_sale, exercise, futures_sale in (("pre", 0.001, 0.00125, 0.0002),
                                                        ("post", 0.0015, 0.0015, 0.0005)):
        options = option_legs + (option_sale + exercise) * premium
        upper = (futures_sale + fees_future) * level + options       # future sold
        lower = (fees_future + stamp_future) * level + options       # future bought
        expected[period] = (-lower, -(lower + futures_sale * level), upper)

    payload = written(tmp_path)["test_b.json"]

    for period, (lower, lower_taxed, upper) in expected.items():
        assert payload["bounds_long_side_untaxed"][period] == [round(lower, 1), round(upper, 1)]
        assert payload["bounds_long_side_taxed"][period] == [round(lower_taxed, 1), round(upper, 1)]
    assert payload["bounds_long_side_untaxed"] == {"pre": [-2.2, 6.7], "post": [-2.5, 14.5]}
    assert payload["bounds_long_side_taxed"] == {"pre": [-7.2, 6.7], "post": [-15.0, 14.5]}


def test_meta_snapshot_reports_coverage_and_the_given_generation_date(tmp_path: Path) -> None:
    payload = written(tmp_path)["meta.json"]

    assert payload["generated"] == "2026-11-25"
    assert payload["test_a"] == {"from": "2019-08-29", "to": "2019-09-05", "index_expiries": 2}
    assert payload["test_b"] == {"from": "2026-03-30", "to": "2026-04-01", "days": 2}
    assert "nseindia.com" in payload["source"]
    assert "Not investment advice" in payload["notice"]


def test_snapshots_are_compact_json_without_nan(tmp_path: Path) -> None:
    paths = write_snapshots(sample_test_a(), sample_test_b(), tmp_path)

    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert ": " not in text and ", \"" not in text
        assert "NaN" not in text


def test_write_snapshots_refuses_to_publish_without_a_placebo_test(tmp_path: Path) -> None:
    incomplete = TestAResult(rows=sample_test_a().rows, headline=sample_test_a().headline,
                             groups=sample_test_a().groups, box_share_placebo=None,
                             oi_log_gap_placebo=None, main_window_welch_t=12.5)

    with pytest.raises(ValueError, match="placebo"):
        write_snapshots(incomplete, sample_test_b(), tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_write_snapshots_refuses_to_publish_test_b_without_both_periods(tmp_path: Path) -> None:
    one_sided = TestBResult(days=sample_test_b().days, pre=sample_test_b().pre, post=None,
                            welch_t=float("nan"), annual_rate=0.055)

    with pytest.raises(ValueError, match="both"):
        write_snapshots(sample_test_a(), one_sided, tmp_path)
    assert list(tmp_path.iterdir()) == []
