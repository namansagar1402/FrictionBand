"""Test A end to end on synthetic old-format archives with hand-computed answers."""
from __future__ import annotations

import datetime as dt
import math
import os
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

from frictionband.study import test_a as study_a
from frictionband.study.test_a import CSV_FIELDS, MAX_PRIOR_DAY_GAP, TestAResult, run_test_a

WriteZip = Callable[[Path, dt.date, Iterable[tuple]], Path]
LAST_TAXED_EXPIRY = dt.date(2019, 8, 29)
WEEK = dt.timedelta(weeks=1)


def expiry_day_legs(expiry: dt.date, taxed: bool, settle: float = 10_000.0) -> list[tuple]:
    """Spot 10,000: one old tax is 12.5 points. Taxed boxes close 14 points cheap, untaxed 1 point."""
    near, far = (95.0, 190.0) if taxed else (99.0, 199.0)
    return [
        ("NIFTY", expiry, "FUT", 0.0, 10_001.0, settle, 1000.0, 1000.0),
        ("NIFTY", expiry, "CE", 9900.0, near, 0.0, 500.0, 100.0),
        ("NIFTY", expiry, "CE", 9800.0, far, 0.0, 200.0, 50.0),
        ("NIFTY", expiry, "PE", 10100.0, near + 1.0, 0.0, 400.0, 300.0),
        ("NIFTY", expiry, "PE", 10200.0, far + 1.0, 0.0, 100.0, 50.0),
        ("NIFTY", expiry, "CE", 10100.0, 0.05, 0.0, 900.0, 1500.0),
        ("NIFTY", expiry, "PE", 9900.0, 0.05, 0.0, 900.0, 900.0),
        ("NIFTY", expiry + 4 * WEEK, "CE", 9900.0, 5000.0, 5000.0, 900.0, 7.0),   # later expiry: ignored
        ("ACC", expiry, "CE", 9900.0, 1.0, 0.0, 900.0, 7.0),                      # not an index: ignored
    ]


def prior_day_legs(expiry: dt.date) -> list[tuple]:
    return [
        ("NIFTY", expiry, "FUT", 0.0, 9_990.0, 9_990.0, 1000.0, 1000.0),
        ("NIFTY", expiry, "CE", 9900.0, 110.0, 110.0, 500.0, 1000.0),
        ("NIFTY", expiry, "CE", 9800.0, 205.0, 205.0, 500.0, 500.0),
        ("NIFTY", expiry, "PE", 10100.0, 112.0, 112.0, 500.0, 1000.0),
        ("NIFTY", expiry, "PE", 10200.0, 207.0, 207.0, 500.0, 500.0),
        ("NIFTY", expiry, "CE", 10100.0, 15.0, 15.0, 500.0, 1000.0),
        ("NIFTY", expiry, "PE", 9900.0, 14.0, 14.0, 500.0, 1000.0),
    ]


def write_expiry(write: WriteZip, raw_dir: Path, expiry: dt.date, settle: float = 10_000.0,
                 prior_gap: int = 1) -> None:
    taxed = expiry < dt.date(2019, 9, 1)
    write(raw_dir, expiry - dt.timedelta(days=prior_gap), prior_day_legs(expiry))
    write(raw_dir, expiry, expiry_day_legs(expiry, taxed, settle))


def both_indices(legs: list[tuple]) -> list[tuple]:
    return legs + [("BANKNIFTY", *leg[1:]) for leg in legs if leg[0] == "NIFTY"]


def count_extractions(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Names of the archives actually opened from here on, in order."""
    opened: list[str] = []
    extract = study_a.panel_rows

    def counting(path: Path) -> list[study_a.PanelRow]:
        opened.append(path.name)
        return extract(path)

    monkeypatch.setattr(study_a, "panel_rows", counting)
    return opened


def test_run_test_a_measures_one_taxed_expiry_as_hand_computed(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    write_expiry(write_old_zip, tmp_path, LAST_TAXED_EXPIRY)

    result = run_test_a(tmp_path)

    assert isinstance(result, TestAResult)
    assert len(result.rows) == 1
    row = result.rows[0]
    assert (row.date, row.symbol, row.period) == (LAST_TAXED_EXPIRY, "NIFTY", "pre")
    assert row.regime == "2 taxed, opt-out"
    assert (row.spot, row.spot_source, row.two_taxes) == (10_000.0, "expiring_future", 25.0)
    assert row.box_main == pytest.approx(14.0)
    assert row.share_main == pytest.approx(0.56)
    assert (row.box_near, row.share_near, row.box_deep, row.share_deep) == (None, None, None, None)
    assert row.oi_itm == pytest.approx(0.1667)                       # 500 left of 3000
    assert row.oi_otm == pytest.approx(1.2)                          # 2400 against 2000
    assert row.oi_log_gap == pytest.approx(round(math.log((500 / 3000) / 1.2), 4))


def test_run_test_a_falls_back_to_implied_spot_without_a_final_settlement(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    legs = [leg for leg in expiry_day_legs(LAST_TAXED_EXPIRY, taxed=True) if leg[2] != "FUT"]
    legs += [("NIFTY", LAST_TAXED_EXPIRY, "CE", 10_000.0, 30.0, 0.0, 800.0, 10.0),
             ("NIFTY", LAST_TAXED_EXPIRY, "PE", 10_000.0, 30.0, 0.0, 800.0, 10.0)]
    write_old_zip(tmp_path, LAST_TAXED_EXPIRY, legs)

    result = run_test_a(tmp_path)

    row = result.rows[0]
    assert (row.spot, row.spot_source) == (10_000.0, "implied")
    assert row.box_main == pytest.approx(14.0)
    assert (row.oi_itm, row.oi_otm, row.oi_log_gap) == (None, None, None)   # no previous day on file


def test_run_test_a_labels_the_three_regimes_by_expiry_date(tmp_path: Path, write_old_zip: WriteZip) -> None:
    for expiry in (dt.date(2017, 8, 24), dt.date(2017, 8, 31), dt.date(2019, 9, 5)):
        write_expiry(write_old_zip, tmp_path, expiry)

    result = run_test_a(tmp_path)

    assert [(row.regime, row.period) for row in result.rows] == [
        ("1 taxed, no opt-out", "pre"), ("2 taxed, opt-out", "pre"), ("3 intrinsic", "post")]
    assert [(group.regime, group.symbol, group.n) for group in result.groups] == [
        (1, "NIFTY", 1), (2, "NIFTY", 1), (3, "NIFTY", 1)]
    assert result.groups[2].regime_label == "Taxed on intrinsic value"
    assert result.box_share_placebo is None
    assert result.oi_log_gap_placebo is None


def test_run_test_a_drops_expiries_without_a_measurable_box(tmp_path: Path, write_old_zip: WriteZip) -> None:
    legs = [leg for leg in expiry_day_legs(LAST_TAXED_EXPIRY, taxed=True) if leg[2] != "PE"]
    write_old_zip(tmp_path, LAST_TAXED_EXPIRY, legs)

    result = run_test_a(tmp_path)

    assert result.rows == ()
    assert result.headline.n_pre == 0
    assert math.isnan(result.headline.mean_share_pre)


def test_run_test_a_summarises_a_step_and_ranks_it_against_placebo_breaks(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    for offset in range(-39, 41):
        write_expiry(write_old_zip, tmp_path, LAST_TAXED_EXPIRY + offset * WEEK)

    result = run_test_a(tmp_path)

    headline = result.headline
    assert (headline.n_pre, headline.n_post) == (40, 40)
    assert headline.mean_share_pre == pytest.approx(0.56)
    assert headline.median_share_post == pytest.approx(0.04)
    assert headline.share_positive_pre == 1.0
    box = result.box_share_placebo
    assert box is not None
    assert box.actual == pytest.approx(0.52)
    assert (box.n_placebos, box.independent_windows) == (2, 2)
    assert box.p_value == pytest.approx(1 / 3)
    assert len(box.shifts) == 2
    interest = result.oi_log_gap_placebo
    assert interest is not None
    assert interest.actual == pytest.approx(0.0)
    assert interest.p_value == 1.0
    assert result.groups[0].mean_box == pytest.approx(14.0)
    assert result.groups[0].oi_itm_mean == pytest.approx(0.1667)
    assert result.groups[1].mean_box == pytest.approx(1.0)


def test_run_test_a_averages_indices_expiring_on_the_same_day_for_the_placebo_series(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    expiry = LAST_TAXED_EXPIRY
    both = expiry_day_legs(expiry, taxed=True) + [
        ("BANKNIFTY", *leg[1:]) for leg in expiry_day_legs(expiry, taxed=False) if leg[0] == "NIFTY"]
    write_old_zip(tmp_path, expiry, both)

    result = run_test_a(tmp_path)

    assert [(row.symbol, row.share_main) for row in result.rows] == [("BANKNIFTY", 0.04), ("NIFTY", 0.56)]


def test_run_test_a_takes_open_interest_from_a_prior_day_up_to_the_maximum_gap_back(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    write_expiry(write_old_zip, tmp_path, LAST_TAXED_EXPIRY, prior_gap=MAX_PRIOR_DAY_GAP)

    row = run_test_a(tmp_path).rows[0]

    assert MAX_PRIOR_DAY_GAP == 4                                    # a weekend plus one holiday
    assert (row.oi_itm, row.oi_otm) == pytest.approx((0.1667, 1.2))


@pytest.mark.parametrize("prior_gap", [5, 6])
def test_run_test_a_gives_no_open_interest_when_the_nearest_earlier_day_is_too_far_back(
        tmp_path: Path, write_old_zip: WriteZip, prior_gap: int) -> None:
    write_expiry(write_old_zip, tmp_path, LAST_TAXED_EXPIRY, prior_gap=prior_gap)    # a missing archive

    row = run_test_a(tmp_path).rows[0]

    assert row.share_main == pytest.approx(0.56)
    assert (row.oi_itm, row.oi_otm, row.oi_log_gap) == (None, None, None)


def test_run_test_a_keeps_zero_in_the_money_retention_and_leaves_only_the_log_gap_undefined(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    expiry = LAST_TAXED_EXPIRY
    in_the_money = {("CE", 9900.0), ("CE", 9800.0), ("PE", 10100.0), ("PE", 10200.0)}
    closed_out = [(*leg[:7], 0.0) if leg[:2] == ("NIFTY", expiry) and (leg[2], leg[3]) in in_the_money else leg
                  for leg in expiry_day_legs(expiry, taxed=True)]
    write_old_zip(tmp_path, expiry - dt.timedelta(days=1), prior_day_legs(expiry))
    write_old_zip(tmp_path, expiry, closed_out)

    result = run_test_a(tmp_path)

    row = result.rows[0]
    assert row.oi_itm == 0.0
    assert row.oi_otm == pytest.approx(1.2)
    assert row.oi_log_gap is None
    assert result.groups[0].oi_itm_mean == 0.0
    assert result.groups[0].oi_otm_mean == pytest.approx(1.2)


def test_run_test_a_writes_one_cache_file_per_archive_and_reuses_it_while_nothing_changes(
        tmp_path: Path, write_old_zip: WriteZip, monkeypatch: pytest.MonkeyPatch) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache" / "panel"
    raw_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    opened = count_extractions(monkeypatch)
    first = run_test_a(raw_dir, cache_dir)

    second = run_test_a(raw_dir, cache_dir)

    assert sorted(path.name for path in cache_dir.iterdir()) == [
        "fo28AUG2019bhav.csv.zip.csv", "fo29AUG2019bhav.csv.zip.csv"]
    assert opened == ["fo28AUG2019bhav.csv.zip", "fo29AUG2019bhav.csv.zip"]      # the first run only
    assert second.rows == first.rows
    assert len(second.rows) == 1


def test_run_test_a_extracts_again_when_an_archive_is_replaced_by_one_of_another_size(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    archive = raw_dir / "fo29AUG2019bhav.csv.zip"
    stamp = archive.stat()
    first = run_test_a(raw_dir, cache_dir)
    write_old_zip(raw_dir, LAST_TAXED_EXPIRY, both_indices(expiry_day_legs(LAST_TAXED_EXPIRY, taxed=True)))
    os.utime(archive, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))                 # same time, new size

    second = run_test_a(raw_dir, cache_dir)

    assert archive.stat().st_size != stamp.st_size
    assert [row.symbol for row in first.rows] == ["NIFTY"]
    assert [row.symbol for row in second.rows] == ["BANKNIFTY", "NIFTY"]


def test_run_test_a_extracts_again_when_an_archive_of_the_same_size_has_a_new_modification_time(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    archive = raw_dir / "fo29AUG2019bhav.csv.zip"
    stamp = archive.stat()
    first = run_test_a(raw_dir, cache_dir)
    legs = expiry_day_legs(LAST_TAXED_EXPIRY, taxed=True)
    cheaper_call = (*legs[1][:4], 91.0, *legs[1][5:])                            # was 95.0: box 16, not 14
    write_old_zip(raw_dir, LAST_TAXED_EXPIRY, [legs[0], cheaper_call, *legs[2:]])
    os.utime(archive, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 1_000_000_000))

    second = run_test_a(raw_dir, cache_dir)

    assert archive.stat().st_size == stamp.st_size
    assert first.rows[0].share_main == pytest.approx(0.56)
    assert second.rows[0].share_main == pytest.approx(0.64)


def test_run_test_a_reports_an_archive_that_became_unreadable_instead_of_using_its_cache(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    run_test_a(raw_dir, cache_dir)
    (raw_dir / "fo29AUG2019bhav.csv.zip").write_bytes(b"no longer a readable archive")

    with pytest.raises(ValueError, match="fo29AUG2019bhav"):
        run_test_a(raw_dir, cache_dir)


def test_run_test_a_extracts_again_when_the_symbol_list_changes(
        tmp_path: Path, write_old_zip: WriteZip, monkeypatch: pytest.MonkeyPatch) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    write_old_zip(raw_dir, LAST_TAXED_EXPIRY, both_indices(expiry_day_legs(LAST_TAXED_EXPIRY, taxed=True)))
    with monkeypatch.context() as patch:
        patch.setattr(study_a, "SYMBOLS", ("NIFTY",))
        narrow = run_test_a(raw_dir, cache_dir)

    wide = run_test_a(raw_dir, cache_dir)

    assert [row.symbol for row in narrow.rows] == ["NIFTY"]
    assert [row.symbol for row in wide.rows] == ["BANKNIFTY", "NIFTY"]


def test_run_test_a_extracts_again_when_the_days_kept_before_expiry_change(
        tmp_path: Path, write_old_zip: WriteZip, monkeypatch: pytest.MonkeyPatch) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    with monkeypatch.context() as patch:
        patch.setattr(study_a, "MAX_DAYS_BEFORE_EXPIRY", 0)
        expiry_day_only = run_test_a(raw_dir, cache_dir)

    with_prior_day = run_test_a(raw_dir, cache_dir)

    assert expiry_day_only.rows[0].oi_itm is None
    assert with_prior_day.rows[0].oi_itm == pytest.approx(0.1667)


def test_run_test_a_extracts_again_when_the_extraction_version_changes(
        tmp_path: Path, write_old_zip: WriteZip, monkeypatch: pytest.MonkeyPatch) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    run_test_a(raw_dir, cache_dir)
    opened = count_extractions(monkeypatch)
    monkeypatch.setattr(study_a, "EXTRACTION_VERSION", study_a.EXTRACTION_VERSION + 1)

    result = run_test_a(raw_dir, cache_dir)
    run_test_a(raw_dir, cache_dir)

    assert opened == ["fo28AUG2019bhav.csv.zip", "fo29AUG2019bhav.csv.zip"]      # once, then cached again
    assert len(result.rows) == 1


def test_run_test_a_rebuilds_a_cache_file_written_in_the_old_layout(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    raw_dir, cache_dir = tmp_path / "raw", tmp_path / "cache"
    raw_dir.mkdir()
    cache_dir.mkdir()
    write_expiry(write_old_zip, raw_dir, LAST_TAXED_EXPIRY)
    old_layout = "date,symbol,expiry,kind,strike,close,contracts,open_int\n"       # header, then no lines
    markers = [cache_dir / f"{archive.name}.csv" for archive in raw_dir.glob("*.zip")]
    for marker in markers:
        marker.write_text(old_layout, encoding="utf-8")

    result = run_test_a(raw_dir, cache_dir)

    assert len(result.rows) == 1
    assert result.rows[0].oi_itm == pytest.approx(0.1667)
    assert all(marker.read_text(encoding="utf-8") != old_layout for marker in markers)


def test_run_test_a_without_cache_dir_leaves_the_raw_folder_untouched(
        tmp_path: Path, write_old_zip: WriteZip) -> None:
    write_expiry(write_old_zip, tmp_path, LAST_TAXED_EXPIRY)
    before = sorted(path.name for path in tmp_path.iterdir())

    run_test_a(tmp_path)

    assert sorted(path.name for path in tmp_path.iterdir()) == before


def test_run_test_a_rejects_a_missing_raw_folder(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        run_test_a(tmp_path / "absent")


def test_expiry_row_csv_form_matches_the_pilot_columns(tmp_path: Path, write_old_zip: WriteZip) -> None:
    write_expiry(write_old_zip, tmp_path, LAST_TAXED_EXPIRY)

    record = run_test_a(tmp_path).rows[0].csv_row()

    assert tuple(record) == CSV_FIELDS == (
        "date", "symbol", "regime", "period", "spot", "spot_source", "two_taxes", "box_main", "share_main",
        "box_near", "share_near", "box_deep", "share_deep", "oi_itm", "oi_otm", "oi_log_gap")
    assert record["date"] == "2019-08-29"
    assert record["box_near"] == ""
    assert record["share_main"] == 0.56
