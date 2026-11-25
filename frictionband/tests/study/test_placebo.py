"""Placebo-date inference on synthetic series with known answers."""
from __future__ import annotations

import datetime as dt

import pytest

from frictionband.study.placebo import PlaceboResult, break_shift, placebo_test

START = dt.date(2019, 1, 3)


def weekly(values: list[float]) -> list[tuple[dt.date, float]]:
    return [(START + dt.timedelta(weeks=index), value) for index, value in enumerate(values)]


def test_break_shift_is_mean_before_minus_mean_after() -> None:
    series = [1.0, 3.0, 0.0, 1.0, 9.0]

    assert break_shift(series, 2, 2) == pytest.approx(2.0 - 0.5)


def test_placebo_test_on_a_clean_step_gives_the_smallest_possible_p_value() -> None:
    dated = weekly([1.0] * 30 + [0.0] * 30)
    event = dated[30][0]

    result = placebo_test(dated, event, window=5)

    assert isinstance(result, PlaceboResult)
    assert result.actual == pytest.approx(1.0)
    assert result.n_placebos == 42            # breaks 5..25 and 35..55, clear of the real one
    assert result.p_value == pytest.approx(1 / 43)
    assert result.independent_windows == 6    # 30 // 10 on each side
    assert result.largest_placebo == 0.0
    assert result.window == 5


def test_placebo_test_returns_every_placebo_shift_with_its_date() -> None:
    dated = weekly([1.0] * 30 + [0.0] * 30)

    result = placebo_test(dated, dated[30][0], window=5)

    assert result is not None
    assert len(result.shifts) == result.n_placebos
    assert result.shifts[0].day == dated[5][0]
    assert result.shifts[-1].day == dated[55][0]
    assert dated[30][0] not in {shift.day for shift in result.shifts}
    assert all(shift.shift == 0.0 for shift in result.shifts)


def test_placebo_test_on_a_flat_series_is_not_significant() -> None:
    dated = weekly([0.25] * 40)

    result = placebo_test(dated, dated[20][0], window=5)

    assert result is not None
    assert result.actual == 0.0
    assert result.p_value == 1.0


def test_placebo_test_reports_the_largest_placebo_and_its_date() -> None:
    values = [1.0] * 30 + [0.0] * 30
    values[10:15] = [1.5] * 5                 # a bump well before the real break
    dated = weekly(values)

    result = placebo_test(dated, dated[30][0], window=5)

    assert result is not None
    assert result.largest_placebo == pytest.approx(-0.5)
    assert result.largest_placebo_date == dated[10][0]
    assert result.p_value == pytest.approx(1 / 43)


def test_placebo_test_uses_first_observation_on_or_after_the_event() -> None:
    dated = weekly([1.0] * 30 + [0.0] * 30)
    between_observations = dated[29][0] + dt.timedelta(days=3)

    result = placebo_test(dated, between_observations, window=5)

    assert result is not None
    assert result.actual == pytest.approx(1.0)


def test_placebo_test_needs_a_full_window_on_both_sides() -> None:
    dated = weekly([1.0] * 4 + [0.0] * 30)

    assert placebo_test(dated, dated[4][0], window=5) is None
    assert placebo_test(dated, dated[-1][0] + dt.timedelta(days=1), window=5) is None


def test_placebo_test_needs_at_least_one_clean_placebo_break() -> None:
    dated = weekly([1.0] * 5 + [0.0] * 5)

    assert placebo_test(dated, dated[5][0], window=5) is None
