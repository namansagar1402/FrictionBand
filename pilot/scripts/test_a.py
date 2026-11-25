"""Test A, full sample: did option prices capitalise India's exercise STT?

Until 31 Aug 2019 an exercised option paid 0.125% of full contract value; from
1 Sep 2019, 0.125% of intrinsic value. A box (in-the-money call at K1 plus
in-the-money put at K2) pays K2 - K1 at expiry, so before the change it should
close below that payoff by up to two tax charges, and at about zero after.

  python -I test_a.py extract <raw_old_dir> <panel_dir>
  python -I test_a.py analyse <panel_dir> <out_dir>

Standard library only: inputs are downloaded files, read in isolated mode.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import pathlib
import statistics
import sys
import zipfile
from typing import Callable, Iterator

SYMBOLS = ("BANKNIFTY", "NIFTY")
OPT_OUT_START = dt.date(2017, 8, 31)   # "do not exercise" facility begins
TAX_CHANGE = dt.date(2019, 9, 1)       # exercise STT base becomes intrinsic value
OLD_RATE = 0.00125
MAIN_WINDOW = (dt.date(2019, 3, 1), dt.date(2020, 2, 29))
MAX_DAYS_BEFORE_EXPIRY = 6
MIN_CONTRACTS = 100
IMPLIED_SPOT_STRIKES = 5
PLACEBO_WINDOW = 20                    # expiries on each side of a break
# Leg depth bands: (lower, upper) as (multiples of the old tax, fraction of index).
BANDS = {"main": ((3.0, None), (None, 0.025)),
         "near": ((1.0, None), (3.0, None)),
         "deep": ((None, 0.025), (None, 0.05))}
OI_BAND = ((1.0, None), (None, 0.025))
PANEL_FIELDS = ("date", "symbol", "expiry", "kind", "strike", "close", "contracts", "open_int")

Chain = dict[tuple[float, str], tuple[float, float, float]]


def to_float(text: str) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        return math.nan


def parse_old_date(text: str) -> dt.date:
    return dt.datetime.strptime(text.strip().title(), "%d-%b-%Y").date()


# ------------------------------------------------------------------- extract

def read_zip_rows(path: pathlib.Path) -> Iterator[dict[str, str]]:
    with zipfile.ZipFile(path) as archive:
        with archive.open(archive.namelist()[0]) as handle:
            yield from csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8", errors="replace"))


def panel_rows(path: pathlib.Path) -> tuple[dt.date | None, list[tuple]]:
    """Near-expiry index options and the expiring future's settlement, for one day."""
    day, kept = None, []
    for row in read_zip_rows(path):
        if day is None:
            day = parse_old_date(row["TIMESTAMP"])
        if row["SYMBOL"] not in SYMBOLS:
            continue
        expiry = parse_old_date(row["EXPIRY_DT"])
        gap = (expiry - day).days
        if row["INSTRUMENT"] == "OPTIDX" and 0 <= gap <= MAX_DAYS_BEFORE_EXPIRY:
            kept.append((day, row["SYMBOL"], expiry, row["OPTION_TYP"], row["STRIKE_PR"],
                         row["CLOSE"], row["CONTRACTS"], row["OPEN_INT"]))
        elif row["INSTRUMENT"] == "FUTIDX" and gap == 0:
            kept.append((day, row["SYMBOL"], expiry, "FUT", "0", row["SETTLE_PR"],
                         row["CONTRACTS"], row["OPEN_INT"]))
    return day, kept


def extract(raw_dir: pathlib.Path, panel_dir: pathlib.Path) -> None:
    panel_dir.mkdir(parents=True, exist_ok=True)
    done = 0
    for path in sorted(raw_dir.glob("fo*bhav.csv.zip")):
        marker = panel_dir / (path.name + ".csv")
        if marker.exists():
            continue
        _, kept = panel_rows(path)
        with marker.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(PANEL_FIELDS)
            writer.writerows(kept)
        done += 1
    print(f"extracted {done} new files into {panel_dir}")


# ---------------------------------------------------------------------- load

def load_panel(panel_dir: pathlib.Path) -> dict:
    """{(symbol, expiry): {"settle": float, "days": {day: Chain}}}"""
    panel: dict = {}
    for path in sorted(panel_dir.glob("*.csv")):
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                key = (row["symbol"], dt.date.fromisoformat(row["expiry"]))
                entry = panel.setdefault(key, {"settle": math.nan, "days": {}})
                day = dt.date.fromisoformat(row["date"])
                if row["kind"] == "FUT":
                    entry["settle"] = to_float(row["close"])
                    continue
                chain = entry["days"].setdefault(day, {})
                chain[(to_float(row["strike"]), row["kind"])] = (
                    to_float(row["close"]), to_float(row["contracts"]), to_float(row["open_int"]))
    return panel


# ------------------------------------------------------------------- measure

def implied_spot(chain: Chain) -> float:
    candidates = []
    for (strike, kind), (call, volume, _) in chain.items():
        if kind != "CE" or volume <= 0:
            continue
        put, put_volume, _ = chain.get((strike, "PE"), (math.nan, 0.0, 0.0))
        if put_volume > 0:
            candidates.append((abs(call - put), strike + call - put))
    nearest = sorted(candidates)[:IMPLIED_SPOT_STRIKES]
    return statistics.median(level for _, level in nearest) if nearest else math.nan


def band_limits(band: tuple, spot: float) -> tuple[float, float]:
    def limit(part: tuple) -> float:
        taxes, fraction = part
        return taxes * OLD_RATE * spot if taxes is not None else fraction * spot
    return limit(band[0]), limit(band[1])


def depth(strike: float, kind: str, spot: float) -> float:
    return spot - strike if kind == "CE" else strike - spot


def box_discount(chain: Chain, spot: float, band: tuple) -> tuple[float, int, int]:
    low, high = band_limits(band, spot)
    calls, puts = [], []
    for (strike, kind), (close, volume, _) in chain.items():
        if low <= depth(strike, kind, spot) <= high and volume >= MIN_CONTRACTS and close > 0:
            (calls if kind == "CE" else puts).append((strike, close))
    if not calls or not puts:
        return math.nan, len(calls), len(puts)
    mean = statistics.fmean
    box = mean(k for k, _ in puts) - mean(k for k, _ in calls) - mean(c for _, c in calls) - mean(p for _, p in puts)
    return box, len(calls), len(puts)


def retained_interest(today: Chain, prior: Chain, spot: float, in_the_money: bool) -> float:
    """Open interest left at the expiry close as a share of the previous day's."""
    low, high = band_limits(OI_BAND, spot)
    now = before = 0.0
    for (strike, kind), (_, _, interest) in today.items():
        signed = depth(strike, kind, spot)
        if low <= (signed if in_the_money else -signed) <= high:
            previous = prior.get((strike, kind), (0.0, 0.0, 0.0))[2]
            if previous > 0:
                now, before = now + interest, before + previous
    return now / before if before > 0 else math.nan


def regime(day: dt.date) -> str:
    if day < OPT_OUT_START:
        return "1 taxed, no opt-out"
    return "2 taxed, opt-out" if day < TAX_CHANGE else "3 intrinsic"


def measure(symbol: str, expiry: dt.date, entry: dict) -> dict | None:
    today = entry["days"].get(expiry)
    if not today:
        return None
    spot, source = entry["settle"], "expiring_future"
    if not spot > 0:
        spot, source = implied_spot(today), "implied"
    if not spot > 0:
        return None
    two_taxes = 2 * OLD_RATE * spot
    row = {"date": expiry.isoformat(), "symbol": symbol, "regime": regime(expiry),
           "period": "pre" if expiry < TAX_CHANGE else "post",
           "spot": round(spot, 2), "spot_source": source, "two_taxes": round(two_taxes, 2)}
    for name, band in BANDS.items():
        box, _, _ = box_discount(today, spot, band)
        row[f"box_{name}"] = round(box, 2) if not math.isnan(box) else ""
        row[f"share_{name}"] = round(box / two_taxes, 4) if not math.isnan(box) else ""
    earlier = [day for day in entry["days"] if day < expiry]
    row["oi_itm"] = row["oi_otm"] = row["oi_log_gap"] = ""
    if earlier:
        prior = entry["days"][max(earlier)]
        itm = retained_interest(today, prior, spot, True)
        otm = retained_interest(today, prior, spot, False)
        if itm > 0 and otm > 0:
            row.update(oi_itm=round(itm, 4), oi_otm=round(otm, 4), oi_log_gap=round(math.log(itm / otm), 4))
    return row


# ---------------------------------------------------------------- statistics

def values(rows: list[dict], field: str, keep: Callable[[dict], bool] = lambda r: True) -> list[float]:
    return [float(r[field]) for r in rows if r[field] != "" and keep(r)]


def welch_t(first: list[float], second: list[float]) -> float:
    if len(first) < 2 or len(second) < 2:
        return math.nan
    spread = statistics.variance(first) / len(first) + statistics.variance(second) / len(second)
    return (statistics.fmean(first) - statistics.fmean(second)) / math.sqrt(spread) if spread > 0 else math.nan


def describe(label: str, sample: list[float]) -> None:
    if not sample:
        print(f"  {label:34}{0:>5}")
        return
    positive = sum(v > 0 for v in sample) / len(sample)
    print(f"  {label:34}{len(sample):>5}{statistics.fmean(sample):>9.3f}{statistics.median(sample):>9.3f}"
          f"{min(sample):>9.3f}{max(sample):>9.3f}{positive:>8.2f}")


def by_date(rows: list[dict], field: str) -> list[tuple[dt.date, float]]:
    """One value per expiry date: the mean across indices expiring that day."""
    grouped: dict[str, list[float]] = {}
    for row in rows:
        if row[field] != "":
            grouped.setdefault(row["date"], []).append(float(row[field]))
    return [(dt.date.fromisoformat(day), statistics.fmean(v)) for day, v in sorted(grouped.items())]


def break_shift(series: list[float], index: int, window: int) -> float:
    return statistics.fmean(series[index - window:index]) - statistics.fmean(series[index:index + window])


def placebo_test(dated: list[tuple[dt.date, float]], event: dt.date, window: int) -> dict:
    """Rank the real before-minus-after shift among shifts at every clean placebo break."""
    days = [day for day, _ in dated]
    series = [value for _, value in dated]
    real = next((i for i, day in enumerate(days) if day >= event), None)
    if real is None or real < window or real + window > len(series):
        return {}
    actual = break_shift(series, real, window)
    placebos = [(days[i], break_shift(series, i, window))
                for i in range(window, len(series) - window + 1)
                if i + window <= real or i - window >= real]
    if not placebos:
        return {}
    extreme = sum(abs(shift) >= abs(actual) for _, shift in placebos)
    largest = max(placebos, key=lambda item: abs(item[1]))
    span = 2 * window
    return {"actual": actual, "n_placebos": len(placebos),
            "independent_windows": real // span + (len(series) - real) // span,
            "p_value": (1 + extreme) / (1 + len(placebos)),
            "largest_placebo": largest[1], "largest_placebo_date": largest[0].isoformat()}


def slope(xs: list[float], ys: list[float]) -> tuple[float, float]:
    mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
    beta = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / sum((x - mean_x) ** 2 for x in xs)
    return beta, mean_y - beta * mean_x


# -------------------------------------------------------------------- report

def report_box(rows: list[dict]) -> None:
    header = f"  {'group':34}{'n':>5}{'mean':>9}{'median':>9}{'min':>9}{'max':>9}{'>0':>8}"
    print("\nBox discount as a share of two old tax charges (1.0 = fully capitalised)\n" + header)
    for symbol in SYMBOLS:
        for name in sorted({r["regime"] for r in rows}):
            describe(f"{symbol} {name}", values(rows, "share_main", lambda r: r["symbol"] == symbol and r["regime"] == name))
    print("\nBox discount in index points\n" + header)
    for symbol in SYMBOLS:
        for period in ("pre", "post"):
            describe(f"{symbol} {period}", values(rows, "box_main", lambda r: r["symbol"] == symbol and r["period"] == period))
    print("\nBy year (share, both indices)\n" + header)
    for year in sorted({r["date"][:4] for r in rows}):
        for period in ("pre", "post"):
            sample = values(rows, "share_main", lambda r: r["date"][:4] == year and r["period"] == period)
            if sample:
                describe(f"{year} {period}", sample)
    print("\nBy leg depth (share, both indices)\n" + header)
    for name in BANDS:
        for period in ("pre", "post"):
            describe(f"{name} {period}", values(rows, f"share_{name}", lambda r: r["period"] == period))
    in_window = lambda r: MAIN_WINDOW[0] <= dt.date.fromisoformat(r["date"]) <= MAIN_WINDOW[1]
    pre = values(rows, "share_main", lambda r: in_window(r) and r["period"] == "pre")
    post = values(rows, "share_main", lambda r: in_window(r) and r["period"] == "post")
    print(f"\nMain window Mar 2019 - Feb 2020: pre mean {statistics.fmean(pre):.3f} (n={len(pre)}), "
          f"post mean {statistics.fmean(post):.3f} (n={len(post)}), Welch t {welch_t(pre, post):.1f}")
    taxed = [r for r in rows if r["period"] == "pre" and r["box_main"] != ""]
    beta, intercept = slope([float(r["two_taxes"]) for r in taxed], [float(r["box_main"]) for r in taxed])
    print(f"Dose (pre-change, box points on two tax charges in points): slope {beta:.3f}, intercept {intercept:.2f}, n={len(taxed)}")


def report_placebo(title: str, dated: list[tuple[dt.date, float]]) -> None:
    result = placebo_test(dated, TAX_CHANGE, PLACEBO_WINDOW)
    if not result:
        print(f"\n{title}: not enough expiries on both sides of 1 Sep 2019 yet")
        return
    print(f"\n{title}: shift at 1 Sep 2019 = {result['actual']:+.3f}; "
          f"{result['n_placebos']} placebo breaks ({result['independent_windows']} non-overlapping), "
          f"largest placebo {result['largest_placebo']:+.3f} on {result['largest_placebo_date']}, "
          f"p = {result['p_value']:.4f}")
    opt_out = next((i for i, (day, _) in enumerate(dated) if day >= OPT_OUT_START), None)
    if opt_out is not None and opt_out >= PLACEBO_WINDOW:
        series = [value for _, value in dated]
        print(f"  shift at the 31 Aug 2017 opt-out date: {break_shift(series, opt_out, PLACEBO_WINDOW):+.3f}")


def report_interest(rows: list[dict]) -> None:
    header = f"  {'group':34}{'n':>5}{'mean':>9}{'median':>9}{'min':>9}{'max':>9}{'>0':>8}"
    print("\nOpen interest left at the expiry close, share of the previous day's\n" + header)
    for name in sorted({r["regime"] for r in rows}):
        for field, label in (("oi_itm", "in the money"), ("oi_otm", "out of the money"), ("oi_log_gap", "log gap ITM-OTM")):
            describe(f"{name[:20]} {label}", values(rows, field, lambda r: r["regime"] == name))


def analyse(panel_dir: pathlib.Path, out_dir: pathlib.Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    panel = load_panel(panel_dir)
    rows = [row for (symbol, expiry), entry in sorted(panel.items(), key=lambda item: (item[0][1], item[0][0]))
            if (row := measure(symbol, expiry, entry)) and row["box_main"] != ""]
    with (out_dir / "test_a_full.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} index-expiries from {rows[0]['date']} to {rows[-1]['date']}")
    report_box(rows)
    report_placebo("Placebo breaks, box share", by_date(rows, "share_main"))
    if values(rows, "oi_log_gap"):
        report_interest(rows)
        report_placebo("Placebo breaks, open-interest log gap", by_date(rows, "oi_log_gap"))


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[0] not in ("extract", "analyse"):
        print(__doc__)
        return 2
    first, second = pathlib.Path(argv[1]), pathlib.Path(argv[2])
    if argv[0] == "extract":
        extract(first, second)
    else:
        analyse(first, second)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
