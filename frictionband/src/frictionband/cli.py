"""Command-line entry point: ``python -m frictionband.cli <command>`` or ``fb <command>``.

Commands
  fetch     polite download of NSE daily F&O files
  test-a    the 2019 exercise-tax test (box discount and open-interest run-off)
  test-b    the 2026 futures-tax test (futures minus synthetic gap)
  export    regenerate the website's JSON files
  costs     itemised statutory costs of one trade or exercise
  regimes   the rates in force on a date, or the whole table
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import datetime as dt
import json
import logging
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from frictionband import __version__
from frictionband.costs import (
    Instrument,
    OptionType,
    Side,
    compute_costs,
    load_regimes,
    regimes_as_json,
)
from frictionband.export import write_snapshots
from frictionband.ingest import fetch
from frictionband.study.placebo import PlaceboResult
from frictionband.study.test_a import CSV_FIELDS, MAIN_WINDOW, TestAResult, run_test_a
from frictionband.study.test_b import DEFAULT_ANNUAL_RATE, TestBResult, WedgeSummary, run_test_b

REGIMES_FILE = "regimes.json"
TEST_A_CSV = "test_a_full.csv"
TEST_B_CSV = "test_b_wedge.csv"
EXIT_OK = 0
EXIT_ERROR = 2


class RequestError(ValueError):
    """A request the command line understood but cannot carry out."""


def emit(text: str) -> None:
    sys.stdout.write(text + "\n")


def emit_json(payload: object) -> None:
    emit(json.dumps(payload, indent=2, default=str))


def emit_error(message: object) -> None:
    sys.stderr.write(f"error: {message}\n")


def iso_date(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"not a date in YYYY-MM-DD form: {text!r}") from error


# ------------------------------------------------------------------- commands

def command_fetch(args: argparse.Namespace) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    builders: dict[str, Callable[[], fetch.Plan]] = {
        "weekdays": lambda: fetch.weekday_plan(args.start, args.end),
        "thursdays": lambda: fetch.thursday_plan(args.start, args.end),
        "prior_thursdays": lambda: fetch.prior_day_plan(args.kind, args.out_dir, args.start, args.end),
    }
    try:
        counts = fetch.run(args.kind, args.out_dir, builders[args.mode]())
    except fetch.FetchAborted as aborted:
        emit_json(aborted.counts)
        emit_error(aborted)
        return EXIT_ERROR
    emit_json(counts)
    failed = counts.get(fetch.STATUS_ERROR, 0)
    if failed:
        emit_error(f"{failed} download(s) failed; see {args.out_dir / fetch.MANIFEST_NAME}")
        return EXIT_ERROR
    return EXIT_OK


def placebo_line(label: str, result: PlaceboResult | None) -> str:
    if result is None:
        return f"{label}: too few expiries on both sides of the event"
    return (f"{label}: shift at the event {result.actual:+.4f}; {result.n_placebos} placebo breaks "
            f"({result.independent_windows} non-overlapping); largest placebo {result.largest_placebo:+.4f} "
            f"on {result.largest_placebo_date.isoformat()}; p = {result.p_value:.4f}")


def describe_test_a(result: TestAResult) -> list[str]:
    head = result.headline
    lines = [
        f"Test A: {len(result.rows)} index-expiries, event {result.event.isoformat()}",
        f"box discount / two old tax charges, before: n={head.n_pre} mean={head.mean_share_pre:.4f} "
        f"median={head.median_share_pre:.4f} share positive={head.share_positive_pre:.2f}",
        f"box discount / two old tax charges, after:  n={head.n_post} mean={head.mean_share_post:.4f} "
        f"median={head.median_share_post:.4f}",
    ]
    lines += [f"  {group.regime_label} | {group.symbol}: n={group.n} mean={group.mean_share:.3f} "
              f"median={group.median_share:.3f} in-the-money OI kept={group.oi_itm_mean} "
              f"out-of-the-money OI kept={group.oi_otm_mean}" for group in result.groups]
    window_start, window_end = MAIN_WINDOW
    lines.append(f"Welch t on box share, {window_start.isoformat()} to {window_end.isoformat()} "
                 f"(before minus after): {result.main_window_welch_t:.2f}")
    lines.append(placebo_line("placebo, box share", result.box_share_placebo))
    lines.append(placebo_line("placebo, open-interest log gap", result.oi_log_gap_placebo))
    return lines


def command_test_a(args: argparse.Namespace) -> int:
    result = run_test_a(args.raw_dir, args.cache)
    if not result.rows:
        raise RequestError(f"no index-expiries found in {args.raw_dir}")
    for line in describe_test_a(result):
        emit(line)
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        with (args.out / TEST_A_CSV).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(CSV_FIELDS))
            writer.writeheader()
            writer.writerows(row.csv_row() for row in result.rows)
        emit(f"wrote {args.out / TEST_A_CSV}")
    return EXIT_OK


def summary_line(label: str, summary: WedgeSummary | None) -> str:
    if summary is None:
        return f"{label}: no usable days"
    return (f"{label}: n={summary.n} p10={summary.p10:.2f} p20={summary.p20:.2f} p50={summary.p50:.2f} "
            f"p80={summary.p80:.2f} p90={summary.p90:.2f} mean={summary.mean:.2f}")


def command_test_b(args: argparse.Namespace) -> int:
    result = run_test_b(args.raw_dir, args.rate)
    if not result.days:
        raise RequestError(f"no usable days found in {args.raw_dir}")
    emit(f"Test B: futures minus synthetic, points at {result.reference_level:.0f}, "
         f"annual rate {result.annual_rate:.3f}, event {result.event.isoformat()}")
    emit(summary_line("before", result.pre))
    emit(summary_line("after ", result.post))
    emit(f"Welch t on means (after minus before): {result.welch_t:.2f}")
    if args.out is not None:
        write_test_b_csv(result, args.out / TEST_B_CSV)
        emit(f"wrote {args.out / TEST_B_CSV}")
    return EXIT_OK


def write_test_b_csv(result: TestBResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{key: value.isoformat() if isinstance(value, dt.date) else value
             for key, value in dataclasses.asdict(day).items()} for day in result.days]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def command_export(args: argparse.Namespace) -> int:
    test_a = run_test_a(args.raw_old_dir, args.cache)
    test_b = run_test_b(args.raw_udiff_dir, args.rate)
    paths = write_snapshots(test_a, test_b, args.web_data_dir)
    regimes_path = args.web_data_dir / REGIMES_FILE
    regimes_path.write_text(json.dumps(regimes_as_json(load_regimes()), separators=(",", ":")), encoding="utf-8")
    for path in [*paths, regimes_path]:
        emit(f"wrote {path} ({path.stat().st_size} bytes)")
    return EXIT_OK


def command_costs(args: argparse.Namespace) -> int:
    side = Side[args.side.upper()]
    price = args.settlement if side is Side.EXERCISE and args.price is None else args.price
    if price is None:
        raise RequestError("--price is required for buy and sell (for exercise it defaults to --settlement)")
    breakdown = compute_costs(
        Instrument[args.instrument.upper()], side, args.date, price, args.quantity,
        brokerage=args.brokerage, settlement_price=args.settlement, strike=args.strike,
        option_type=None if args.type is None else OptionType[args.type.upper()],
    )
    emit_json(breakdown.as_dict())
    return EXIT_OK


def command_regimes(args: argparse.Namespace) -> int:
    table = load_regimes()
    emit_json(regimes_as_json(table) if args.date is None else dataclasses.asdict(table.at(args.date)))
    return EXIT_OK


# --------------------------------------------------------------------- parser

def add_fetch(commands: argparse._SubParsersAction) -> None:
    parser = commands.add_parser("fetch", help="download NSE daily F&O files, politely")
    parser.add_argument("kind", choices=("old", "udiff"), help="file format: old (to Jul 2024) or udiff")
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("mode", choices=("weekdays", "thursdays", "prior_thursdays"))
    parser.add_argument("start", type=iso_date)
    parser.add_argument("end", type=iso_date)
    parser.set_defaults(handler=command_fetch)


def add_tests(commands: argparse._SubParsersAction) -> None:
    test_a = commands.add_parser("test-a", help="2019 exercise-tax test")
    test_a.add_argument("raw_dir", type=Path, help="folder of old-format bhavcopy zips")
    test_a.add_argument("--cache", type=Path, default=None, help="folder for the per-file extraction cache")
    test_a.add_argument("--out", type=Path, default=None, help="folder for the per-expiry CSV")
    test_a.set_defaults(handler=command_test_a)

    test_b = commands.add_parser("test-b", help="2026 futures-tax test")
    test_b.add_argument("raw_dir", type=Path, help="folder of UDiFF bhavcopy zips")
    test_b.add_argument("--rate", type=float, default=DEFAULT_ANNUAL_RATE,
                        help=f"annual interest rate (default {DEFAULT_ANNUAL_RATE})")
    test_b.add_argument("--out", type=Path, default=None, help="folder for the per-day CSV")
    test_b.set_defaults(handler=command_test_b)

    export = commands.add_parser("export", help="regenerate the website's JSON files")
    export.add_argument("raw_old_dir", type=Path)
    export.add_argument("raw_udiff_dir", type=Path)
    export.add_argument("web_data_dir", type=Path)
    export.add_argument("--cache", type=Path, default=None)
    export.add_argument("--rate", type=float, default=DEFAULT_ANNUAL_RATE,
                        help=f"annual interest rate (default {DEFAULT_ANNUAL_RATE})")
    export.set_defaults(handler=command_export)


def add_costs(commands: argparse._SubParsersAction) -> None:
    costs = commands.add_parser("costs", help="itemised statutory costs of one trade or exercise")
    costs.add_argument("--date", type=iso_date, required=True)
    costs.add_argument("--instrument", choices=("option", "future"), required=True)
    costs.add_argument("--side", choices=("buy", "sell", "exercise"), required=True)
    costs.add_argument("--price", type=float, default=None, help="premium (options) or traded price (futures)")
    costs.add_argument("--quantity", type=int, required=True, help="units, i.e. lots x lot size")
    costs.add_argument("--brokerage", type=float, default=0.0, help="rupees for the order")
    costs.add_argument("--settlement", type=float, default=None, help="settlement price, for exercise")
    costs.add_argument("--strike", type=float, default=None, help="strike, for exercise")
    costs.add_argument("--type", choices=("call", "put"), default=None, help="option type, for exercise")
    costs.set_defaults(handler=command_costs)

    regimes = commands.add_parser("regimes", help="rates in force on a date, or the whole table")
    regimes.add_argument("--date", type=iso_date, default=None)
    regimes.set_defaults(handler=command_regimes)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fb", description="FrictionBand command line")
    parser.add_argument("--version", action="version", version=f"frictionband {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    add_fetch(commands)
    add_tests(commands)
    add_costs(commands)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (ValueError, OSError) as error:
        emit_error(error)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
