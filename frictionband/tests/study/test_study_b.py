"""Test B end to end on synthetic UDiFF archives with hand-computed answers."""
from __future__ import annotations

import datetime as dt
import math
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

from frictionband.study.test_b import TestBResult, run_test_b

WriteZip = Callable[[Path, dt.date, Iterable[tuple]], Path]
LOT = 65.0


def pair(expiry: dt.date, strike: float, future: float, gap: float, lots: float = 600.0) -> list[tuple]:
    """A call and put priced so that future minus synthetic forward equals `gap` at a zero rate."""
    put = 500.0
    call = put + (future - strike - gap)
    return [("NIFTY", expiry, "CE", strike, call, lots, 1000.0, LOT),
            ("NIFTY", expiry, "PE", strike, put, lots, 1000.0, LOT)]


def day_legs(day: dt.date, gaps: tuple[float, float, float], future: float = 25_000.0) -> list[tuple]:
    expiry = day + dt.timedelta(days=20)
    step = future / 250
    legs = [("NIFTY", expiry, "FUT", 0.0, future, 1000.0, 5000.0, LOT)]
    for strike, gap in zip((future - step, future, future + step), gaps):
        legs += pair(expiry, strike, future, gap)
    return legs


def test_run_test_b_measures_one_day_as_hand_computed(tmp_path: Path, write_udiff_zip: WriteZip) -> None:
    day = dt.date(2026, 3, 2)
    expiry = day + dt.timedelta(days=20)
    noise = [
        ("NIFTY", day + dt.timedelta(days=3), "FUT", 0.0, 24_000.0, 200.0, 700.0, LOT),   # expires too soon
        ("NIFTY", day + dt.timedelta(days=50), "FUT", 0.0, 26_000.0, 10.0, 300.0, LOT),   # expires too late
        *pair(expiry, 25_300.0, 25_000.0, 400.0),                                         # beyond 1%
        *pair(expiry, 24_950.0, 25_000.0, 400.0, lots=499.0),                             # too thin
        *pair(day + dt.timedelta(days=50), 25_000.0, 25_000.0, 400.0),                    # other expiry
        ("BANKNIFTY", expiry, "FUT", 0.0, 60_000.0, 900.0, 900.0, 30.0),                  # other index
    ]
    write_udiff_zip(tmp_path, day, day_legs(day, (-4.0, -5.0, -9.0)) + noise)

    result = run_test_b(tmp_path, annual_rate=0.0)

    assert isinstance(result, TestBResult)
    assert len(result.days) == 1
    row = result.days[0]
    assert (row.date, row.period, row.expiry, row.days_to_expiry) == (day, "pre", expiry, 20)
    assert (row.future, row.n_strikes) == (25_000.0, 3)
    assert row.gap_median_scaled == pytest.approx(-5.0)
    assert row.gap_iqr_scaled == pytest.approx(2.5)               # quartiles -7.0 and -4.5
    assert row.futures_units == (1000.0 + 200.0 + 10.0) * LOT
    assert row.options_units == (6 * 600.0 + 2 * 600.0 + 2 * 499.0 + 2 * 600.0) * LOT
    assert row.futures_open_interest == 5000.0 + 700.0 + 300.0


def test_run_test_b_scales_the_gap_to_the_reference_index_level(
        tmp_path: Path, write_udiff_zip: WriteZip) -> None:
    day = dt.date(2026, 3, 2)
    write_udiff_zip(tmp_path, day, day_legs(day, (-4.0, -5.0, -9.0), future=12_500.0))

    result = run_test_b(tmp_path, annual_rate=0.0)

    assert result.days[0].gap_median_scaled == pytest.approx(-10.0)
    assert result.days[0].gap_iqr_scaled == pytest.approx(5.0)


def test_run_test_b_compounds_the_option_leg_at_the_annual_rate(
        tmp_path: Path, write_udiff_zip: WriteZip) -> None:
    day = dt.date(2026, 3, 2)
    write_udiff_zip(tmp_path, day, day_legs(day, (-5.0, -5.0, -5.0)))

    result = run_test_b(tmp_path, annual_rate=0.055)

    carry = math.exp(0.055 * 20 / 365)
    assert result.annual_rate == 0.055
    assert result.days[0].gap_median_scaled == pytest.approx(round(-carry * 5.0, 2))   # at-the-money strike


def test_run_test_b_drops_days_with_too_few_strikes_or_no_eligible_future(
        tmp_path: Path, write_udiff_zip: WriteZip) -> None:
    thin_day, short_day = dt.date(2026, 3, 2), dt.date(2026, 3, 3)
    write_udiff_zip(tmp_path, thin_day, day_legs(thin_day, (-4.0, -5.0, -9.0))[:5])       # two strikes only
    write_udiff_zip(tmp_path, short_day, [("NIFTY", short_day + dt.timedelta(days=7), "FUT", 0.0, 25_000.0,
                                           900.0, 900.0, LOT)])

    result = run_test_b(tmp_path, annual_rate=0.0)

    assert result.days == ()
    assert result.pre is None
    assert result.post is None


def test_run_test_b_summarises_each_side_of_the_event_with_interpolated_quantiles(
        tmp_path: Path, write_udiff_zip: WriteZip) -> None:
    for index in range(5):
        before = dt.date(2026, 3, 23) + dt.timedelta(days=index)
        after = dt.date(2026, 4, 1) + dt.timedelta(days=index)
        write_udiff_zip(tmp_path, before, day_legs(before, (-(index + 1.0),) * 3))
        write_udiff_zip(tmp_path, after, day_legs(after, (-2.0 * (index + 1.0),) * 3))

    result = run_test_b(tmp_path, annual_rate=0.0)

    assert [row.period for row in result.days] == ["pre"] * 5 + ["post"] * 5
    assert result.pre is not None and result.post is not None
    assert (result.pre.n, result.post.n) == (5, 5)
    assert result.pre.mean == pytest.approx(-3.0)
    assert (result.pre.p20, result.pre.p50, result.pre.p80) == pytest.approx((-4.2, -3.0, -1.8))
    assert (result.post.p10, result.post.p50, result.post.p90) == pytest.approx((-9.2, -6.0, -2.8))
    assert result.welch_t == pytest.approx((-6.0 + 3.0) / math.sqrt(10.0 / 5 + 2.5 / 5))


def test_run_test_b_counts_a_trade_date_once_when_its_archive_is_present_twice(
        tmp_path: Path, write_udiff_zip: WriteZip) -> None:
    days = [dt.date(2026, 3, 2), dt.date(2026, 3, 3), dt.date(2026, 3, 4)]
    for day, gap in zip(days, (-2.0, -4.0, -9.0)):
        write_udiff_zip(tmp_path, day, day_legs(day, (gap,) * 3))
    later_copy = write_udiff_zip(tmp_path, days[2], day_legs(days[2], (-30.0,) * 3))
    later_copy.rename(tmp_path / "second_copy_of_20260304.zip")                           # sorts last
    write_udiff_zip(tmp_path, days[2], day_legs(days[2], (-9.0,) * 3))

    result = run_test_b(tmp_path, annual_rate=0.0)

    assert sorted(path.name for path in tmp_path.iterdir())[-1] == "second_copy_of_20260304.zip"
    assert [row.date for row in result.days] == days
    assert [row.gap_median_scaled for row in result.days] == [-2.0, -4.0, -9.0]
    assert result.pre is not None
    assert (result.pre.n, result.pre.p50) == (3, pytest.approx(-4.0))


@pytest.mark.parametrize("close", [math.nan, 0.0, -25_000.0, math.inf])
def test_run_test_b_skips_a_day_whose_futures_close_is_not_a_positive_finite_number(
        tmp_path: Path, write_udiff_zip: WriteZip, close: float) -> None:
    good_days = [dt.date(2026, 3, 2), dt.date(2026, 3, 4)]
    bad_day = dt.date(2026, 3, 3)
    for day, gap in zip(good_days, (-2.0, -4.0)):
        write_udiff_zip(tmp_path, day, day_legs(day, (gap,) * 3))
    unpriced = [(*leg[:4], close, *leg[5:]) if leg[2] == "FUT" else leg
                for leg in day_legs(bad_day, (-9.0,) * 3)]
    write_udiff_zip(tmp_path, bad_day, unpriced)

    result = run_test_b(tmp_path, annual_rate=0.0)

    assert [row.date for row in result.days] == good_days
    assert result.pre is not None
    assert (result.pre.n, result.pre.mean, result.pre.p50) == (2, pytest.approx(-3.0), pytest.approx(-3.0))


def test_run_test_b_rejects_a_missing_raw_folder(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        run_test_b(tmp_path / "absent")
