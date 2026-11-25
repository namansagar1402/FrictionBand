"""Regression against the downloaded NSE archives: the port must reproduce the pilot's numbers.

Skipped unless FRICTIONBAND_RAW_OLD and FRICTIONBAND_RAW_UDIFF point at the raw folders;
FRICTIONBAND_CACHE may name a Test A extraction cache to reuse (about 30 s is saved).

The archives are downloaded files, so this process never opens them: a child interpreter
started in isolated mode (``python -I``) runs both tests and writes the snapshots, and the
assertions here read only those snapshots.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

RAW_OLD = os.environ.get("FRICTIONBAND_RAW_OLD", "")
RAW_UDIFF = os.environ.get("FRICTIONBAND_RAW_UDIFF", "")
CACHE = os.environ.get("FRICTIONBAND_CACHE", "")
PROJECT = Path(__file__).resolve().parents[2]
WEB_DATA = PROJECT / "web" / "public" / "data"
SNAPSHOTS = ("test_a.json", "test_b.json", "meta.json")
ISOLATED_RUN = """
import sys
from pathlib import Path
src, raw_old, raw_udiff, cache, out_dir = sys.argv[1:6]
sys.path.insert(0, src)
from frictionband.export import write_snapshots
from frictionband.study.test_a import run_test_a
from frictionband.study.test_b import run_test_b
test_a = run_test_a(Path(raw_old), Path(cache) if cache else None)
test_b = run_test_b(Path(raw_udiff), annual_rate=0.055)
write_snapshots(test_a, test_b, Path(out_dir))
"""

requires_archives = pytest.mark.skipif(
    not (RAW_OLD and RAW_UDIFF and Path(RAW_OLD).is_dir() and Path(RAW_UDIFF).is_dir()),
    reason="set FRICTIONBAND_RAW_OLD and FRICTIONBAND_RAW_UDIFF to the downloaded archives")


@pytest.fixture(scope="module")
def snapshots(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    out_dir = tmp_path_factory.mktemp("snapshots")
    command = [sys.executable, "-I", "-c", ISOLATED_RUN, str(PROJECT / "src"), RAW_OLD, RAW_UDIFF, CACHE,
               str(out_dir)]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    assert completed.returncode == 0, completed.stderr
    return {name: json.loads((out_dir / name).read_text(encoding="utf-8")) for name in SNAPSHOTS}


def differences(ours: Any, theirs: Any, where: str = "$") -> list[str]:
    """Paths at which two JSON documents differ, comparing numbers with a tolerance."""
    if isinstance(theirs, dict) and isinstance(ours, dict):
        if list(ours) != list(theirs):
            return [f"{where}: keys {list(ours)} != {list(theirs)}"]
        return [item for key in theirs for item in differences(ours[key], theirs[key], f"{where}.{key}")]
    if isinstance(theirs, list) and isinstance(ours, list):
        if len(ours) != len(theirs):
            return [f"{where}: length {len(ours)} != {len(theirs)}"]
        return [item for index, pair in enumerate(zip(ours, theirs))
                for item in differences(pair[0], pair[1], f"{where}[{index}]")]
    numeric = (int, float)
    if isinstance(theirs, numeric) and isinstance(ours, numeric) and not isinstance(theirs, bool):
        return [] if abs(ours - theirs) <= 1e-9 else [f"{where}: {ours} != {theirs}"]
    return [] if ours == theirs else [f"{where}: {ours!r} != {theirs!r}"]


def test_differences_reports_value_key_and_length_mismatches() -> None:
    ours = {"a": 1.0, "b": [1, 2], "c": {"x": None}}

    assert differences(ours, {"a": 1.0 + 1e-12, "b": [1, 2], "c": {"x": None}}) == []
    assert differences(ours, {"a": 1.1, "b": [1, 2], "c": {"x": None}}) == ["$.a: 1.0 != 1.1"]
    assert differences(ours, {"a": 1.0, "b": [1], "c": {"x": None}}) == ["$.b: length 2 != 1"]
    assert len(differences(ours, {"a": 1.0, "b": [1, 2], "c": {"y": None}})) == 1


@pytest.mark.realdata
@requires_archives
def test_test_a_reproduces_the_pilot_headline(snapshots: dict[str, Any]) -> None:
    headline = snapshots["test_a.json"]["headline"]

    assert snapshots["meta.json"]["test_a"]["index_expiries"] == 437
    assert len(snapshots["test_a.json"]["expiries"]) == 437
    assert (headline["n_pre"], headline["n_post"]) == (193, 244)
    assert (headline["mean_share_pre"], headline["median_share_pre"]) == (0.4793, 0.4583)
    assert (headline["mean_share_post"], headline["median_share_post"]) == (0.0624, 0.0198)


@pytest.mark.realdata
@requires_archives
def test_test_a_reproduces_the_pilot_placebo_inference(snapshots: dict[str, Any]) -> None:
    box = snapshots["test_a.json"]["placebo"]["box_share"]
    interest = snapshots["test_a.json"]["placebo"]["oi_log_gap"]

    assert (box["actual"], box["n_placebos"], box["p_value"]) == (0.4948, 183, 0.0054)
    assert (box["largest_placebo"], box["largest_placebo_date"]) == (0.1006, "2021-04-08")
    assert len(box["shifts"]) == 183
    assert (interest["actual"], interest["n_placebos"], interest["p_value"]) == (-1.6222, 183, 0.0054)
    assert (interest["largest_placebo"], interest["largest_placebo_date"]) == (-0.6343, "2019-01-17")


@pytest.mark.realdata
@requires_archives
def test_test_a_takes_open_interest_from_the_true_previous_day_around_muhurat_sessions(
        snapshots: dict[str, Any]) -> None:
    """The day before each of these expiries is a special session whose archive was once missing."""
    rows = {(row["d"], row["s"]): (row["oi_itm"], row["oi_otm"])
            for row in snapshots["test_a.json"]["expiries"]}
    groups = {(group["regime"], group["symbol"]): (group["oi_itm_mean"], group["oi_otm_mean"])
              for group in snapshots["test_a.json"]["groups"]}

    assert rows[("2017-10-18", "BANKNIFTY")] == (0.0631, 2.4683)
    assert rows[("2018-11-06", "BANKNIFTY")] == (0.0573, 1.6084)
    assert rows[("2021-11-03", "BANKNIFTY")] == (0.434, 1.346)
    assert rows[("2021-11-03", "NIFTY")] == (0.6199, 0.7163)
    assert all(itm is not None and otm is not None for itm, otm in rows.values())
    assert groups == {(1, "BANKNIFTY"): (0.1477, 1.8486), (1, "NIFTY"): (0.1961, 1.1914),
                      (2, "BANKNIFTY"): (0.1019, 1.9844), (2, "NIFTY"): (0.1393, 1.3828),
                      (3, "BANKNIFTY"): (0.6413, 2.1146), (3, "NIFTY"): (0.53, 1.4831)}


@pytest.mark.realdata
@requires_archives
def test_test_b_reproduces_the_pilot_quantiles(snapshots: dict[str, Any]) -> None:
    quantiles = snapshots["test_b.json"]["quantiles"]

    assert snapshots["test_b.json"]["annual_rate"] == 0.055
    assert [quantiles["pre"][key] for key in ("n", "p20", "p50", "p80")] == [42, -7.14, -4.99, -2.85]
    assert [quantiles["post"][key] for key in ("n", "p20", "p50", "p80")] == [39, -14.59, -8.32, -2.75]


@pytest.mark.realdata
@requires_archives
def test_test_b_bounds_are_the_ones_the_cost_engine_gives(snapshots: dict[str, Any]) -> None:
    test_b = snapshots["test_b.json"]

    assert test_b["bounds_long_side_untaxed"] == {"pre": [-2.2, 6.7], "post": [-2.5, 14.5]}
    assert test_b["bounds_long_side_taxed"] == {"pre": [-7.2, 6.7], "post": [-15.0, 14.5]}


@pytest.mark.realdata
@requires_archives
@pytest.mark.parametrize("name", SNAPSHOTS)
def test_snapshots_from_real_data_equal_the_files_the_website_ships(
        snapshots: dict[str, Any], name: str) -> None:
    reference = WEB_DATA / name
    if not reference.exists():
        pytest.skip(f"{reference} is not present")
    shipped = json.loads(reference.read_text(encoding="utf-8"))
    ours = dict(snapshots[name])
    if name == "meta.json":
        ours["generated"] = shipped["generated"]

    assert differences(ours, shipped) == []
