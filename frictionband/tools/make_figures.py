"""Publication figures for the FrictionBand report.

Reads the four derived JSON files (test_a, test_b, regimes, meta) and writes
eight figures, each as PNG (300 dpi) and SVG, plus ``captions.md``.

Run from the folder that contains ``frictionband``::

    python frictionband/tools/make_figures.py [--data-dir DIR] [--out-dir DIR]

Only matplotlib and the standard library are used. Output is deterministic:
the jitter seed is fixed and no timestamps are embedded.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from dataclasses import dataclass
from datetime import date
from itertools import groupby
from pathlib import Path
from typing import Any, Callable, Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator, NullLocator  # noqa: E402

# ------------------------------------------------------------------ constants

PROJECT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PROJECT_DIR / "web" / "public" / "data"
DEFAULT_OUT_DIR = PROJECT_DIR / "reports" / "figures"
DATA_FILES = ("test_a", "test_b", "regimes", "meta")

MM = 1 / 25.4  # inches per millimetre
COLUMN_W = 90 * MM  # single A4 column
FULL_W = 180 * MM  # full A4 text width
PNG_DPI = 300
TEXT_PT = 9
TITLE_PT = 10

OCHRE = "#B45309"  # taxed / before side
INDIGO = "#3B5BDB"  # after side
PURPLE = "#8E3B9E"  # Bank Nifty
TEAL = "#12978B"  # Nifty
INK = "#1F2937"
MUTED = "#6B7280"
GRID = "#E5E7EB"
BAR_GREY = "#9CA3AF"

JITTER_SEED = 20190901
JITTER_HALF_WIDTH = 0.24
SHARE_CLIP = (-0.2, 1.0)  # y-limits of figure 1; values beyond sit on the edge
HIST_BINS = 24
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
REGIME_SHORT = {
    1: "Contract\nvalue,\nno opt-out",
    2: "Contract\nvalue, with\nopt-out",
    3: "Intrinsic\nvalue",
}
SAVE_METADATA: dict[str, dict[str, Any]] = {
    "png": {"Software": "frictionband make_figures"},
    "svg": {"Date": None, "Creator": "frictionband make_figures"},
}


@dataclass(frozen=True)
class IndexStyle:
    label: str
    colour: str
    marker: str
    filled: bool


INDEX_STYLE = {
    "BANKNIFTY": IndexStyle("Bank Nifty", PURPLE, "o", True),
    "NIFTY": IndexStyle("Nifty", TEAL, "D", False),
}
PERIOD_STYLE = {"pre": (OCHRE, "o", "Before"), "post": (INDIGO, "s", "After")}


@dataclass(frozen=True)
class Data:
    test_a: dict[str, Any]
    test_b: dict[str, Any]
    regimes: dict[str, Any]
    meta: dict[str, Any]


# -------------------------------------------------------------------- helpers


def load_json(path: Path) -> dict[str, Any]:
    """Read one JSON object, failing with the path in the message."""
    try:
        with path.open(encoding="utf-8") as handle:
            loaded = json.load(handle)
    except FileNotFoundError as exc:
        raise ValueError(f"data file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(loaded, dict):
        raise ValueError(f"{path}: expected a JSON object at the top level")
    return loaded


def require(mapping: dict[str, Any], keys: Sequence[str], context: str) -> None:
    missing = [key for key in keys if key not in mapping]
    if missing:
        raise ValueError(f"{context}: missing key(s) {', '.join(missing)}")


def load_data(data_dir: Path) -> Data:
    loaded = {name: load_json(data_dir / f"{name}.json") for name in DATA_FILES}
    a_keys = ("event", "opt_out_start", "old_rate", "headline", "groups", "placebo", "expiries")
    b_keys = ("event", "quantiles", "shift", "days", "bounds_long_side_untaxed", "bounds_long_side_taxed")
    require(loaded["test_a"], a_keys, "test_a")
    require(loaded["test_b"], b_keys, "test_b")
    require(loaded["regimes"], ("stt",), "regimes")
    require(loaded["meta"], ("generated", "test_a", "test_b"), "meta")
    if not loaded["test_a"]["expiries"] or not loaded["test_b"]["days"]:
        raise ValueError("test_a.expiries and test_b.days must not be empty")
    return Data(**loaded)


def day(text: str) -> date:
    return date.fromisoformat(text)


def num(when: date) -> float:
    """Matplotlib date number for a calendar date."""
    return float(mdates.date2num(when))


def fmt_date(when: date) -> str:
    return f"{when.day} {MONTHS[when.month - 1]} {when.year}"


def pct(rate: float) -> str:
    """A rate such as 0.00125 as the text '0.125%'."""
    return f"{rate * 100:.4g}%"


def signed(value: float, spec: str = "") -> str:
    """A number as text with a typographic minus sign."""
    return format(value, spec).replace("-", "−")


def side_colour(regime: int) -> str:
    return INDIGO if regime == 3 else OCHRE


def apply_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": TEXT_PT,
        "axes.titlesize": TEXT_PT, "axes.labelsize": TEXT_PT, "legend.fontsize": TEXT_PT,
        "xtick.labelsize": TEXT_PT, "ytick.labelsize": TEXT_PT, "figure.titlesize": TITLE_PT,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 3, "ytick.major.size": 3,
        "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.5,
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "figure.constrained_layout.use": True, "legend.frameon": False,
        "hatch.linewidth": 0.6, "svg.fonttype": "path", "svg.hashsalt": "frictionband",
    })


def new_figure(width: float, height_mm: float, title: str, **subplot_kw: Any) -> tuple[Figure, Any]:
    fig, axes = plt.subplots(figsize=(width, height_mm * MM), **subplot_kw)
    fig.suptitle(title, x=0.012, ha="left")
    return fig, axes


def save_figure(fig: Figure, out_dir: Path, stem: str) -> list[Path]:
    paths = []
    for extension, metadata in SAVE_METADATA.items():
        path = out_dir / f"{stem}.{extension}"
        fig.savefig(path, dpi=PNG_DPI, metadata=metadata)
        paths.append(path)
    plt.close(fig)
    return paths


def index_handles(size: float = 4.5) -> list[Line2D]:
    return [
        Line2D([], [], ls="none", marker=s.marker, ms=size, mec=s.colour, mew=0.8,
               mfc=s.colour if s.filled else "none", label=s.label)
        for s in INDEX_STYLE.values()
    ]


def scatter_index(
    ax: Axes, xs: Sequence[float], ys: Sequence[float], symbol: str,
    *, size: float = 11, clip: tuple[float, float] | None = None,
) -> int:
    """Scatter one index; values outside ``clip`` are drawn as carets on the edge."""
    style = INDEX_STYLE[symbol]
    common = {"edgecolors": style.colour, "linewidths": 0.7, "zorder": 3,
              "facecolors": style.colour if style.filled else "none"}
    low, high = clip if clip else (float("-inf"), float("inf"))
    inside = [(x, y) for x, y in zip(xs, ys) if low <= y <= high]
    ax.scatter([p[0] for p in inside], [p[1] for p in inside], s=size, marker=style.marker,
               alpha=0.8, **common)
    above = [x for x, y in zip(xs, ys) if y > high]
    below = [x for x, y in zip(xs, ys) if y < low]
    for edge_xs, edge_y, caret in ((above, high, "^"), (below, low, "v")):
        if edge_xs:  # an empty collection would draw a stray marker at the figure origin
            ax.scatter(edge_xs, [edge_y] * len(edge_xs), s=size * 2, marker=caret, clip_on=False, **common)
    return len(above) + len(below)


def event_rule(ax: Axes, when: date, label: str, *, inside: bool = False, ha: str = "left") -> None:
    """Vertical rule with a direct label above the axes (or just inside the top)."""
    ax.axvline(num(when), color=INK, lw=0.8, ls=(0, (4, 2)), zorder=2)
    y, va, lift = (0.985, "top", 0) if inside else (1.0, "bottom", 3)
    ax.annotate(label, xy=(num(when), y), xycoords=("data", "axes fraction"),
                xytext=(4 if ha == "left" else -4, lift), textcoords="offset points",
                ha=ha, va=va, linespacing=1.15)


def year_axis(ax: Axes, every: int = 1) -> None:
    ax.xaxis.set_major_locator(mdates.YearLocator(every))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.xaxis.set_minor_locator(NullLocator())


def share_guides(ax: Axes) -> None:
    """Zero line and a faint guide at one half."""
    ax.axhline(0, color=INK, lw=0.7, zorder=1)
    ax.axhline(0.5, color=MUTED, lw=0.6, ls=(0, (1, 2)), zorder=1)


def weighted_group_mean(groups: Sequence[dict[str, Any]], regime: int, key: str) -> float:
    rows = [g for g in groups if g["regime"] == regime and g[key] is not None]
    total = sum(g["n"] for g in rows)
    if total == 0:
        raise ValueError(f"groups: no rows with {key} for regime {regime}")
    return sum(g["n"] * g[key] for g in rows) / total


def regime_tick_labels(groups: Sequence[dict[str, Any]]) -> list[str]:
    counts = {r: sum(g["n"] for g in groups if g["regime"] == r) for r in REGIME_SHORT}
    return [f"{REGIME_SHORT[r]}\n(n = {counts[r]})" for r in REGIME_SHORT]


# ------------------------------------------------------------------- figure 1


def fig1_box_share_timeseries(data: Data) -> Figure:
    a = data.test_a
    head = a["headline"]
    event, opt_out = day(a["event"]), day(a["opt_out_start"])
    fig, ax = new_figure(FULL_W, 86, "Box discount as a share of two old tax charges, per expiry")
    clipped = 0
    for symbol in INDEX_STYLE:
        rows = [r for r in a["expiries"] if r["s"] == symbol]
        clipped += scatter_index(ax, [num(day(r["d"])) for r in rows], [r["share"] for r in rows],
                                 symbol, clip=SHARE_CLIP)
    first, last = (day(a["expiries"][i]["d"]) for i in (0, -1))
    spans = ((first, event, head["median_share_pre"], OCHRE, "before"),
             (event, last, head["median_share_post"], INDIGO, "after"))
    handles = index_handles()
    for start, end, median, colour, side in spans:
        ax.hlines(median, num(start), num(end), color=colour, lw=1.6, ls=(0, (5, 2)), zorder=4)
        handles.append(Line2D([], [], color=colour, lw=1.6, ls=(0, (5, 2)),
                              label=f"Median {side} {fmt_date(event)} ({median:.2f})"))
    handles.append(Line2D([], [], ls="none", marker="^", ms=5, mfc="none", mec=INK,
                          label=f"Above axis limit ({clipped} expiries)"))
    share_guides(ax)
    event_rule(ax, opt_out, f"{fmt_date(opt_out)}\nopt-out facility begins")
    event_rule(ax, event, f"{fmt_date(event)}\ntax base changes to intrinsic value")
    ax.set_ylim(*SHARE_CLIP)
    ax.yaxis.set_major_locator(FixedLocator([0, 0.25, 0.5, 0.75, 1.0]))
    ax.set_xlim(num(first) - 45, num(last) + 45)
    year_axis(ax)
    ax.set_xlabel("Expiry date")
    ax.set_ylabel("Box discount ÷ two tax charges (ratio)")
    fig.legend(handles=handles, loc="outside lower center", ncol=3, columnspacing=1.6)
    return fig


# ------------------------------------------------------------------- figure 2


def draw_box(ax: Axes, x: float, values: Sequence[float], colour: str) -> None:
    ax.boxplot(
        [list(values)], positions=[x], widths=0.72, patch_artist=True, showfliers=False,
        boxprops={"facecolor": to_rgba(colour, 0.12), "edgecolor": colour, "linewidth": 0.9},
        medianprops={"color": colour, "linewidth": 1.8},
        whiskerprops={"color": colour, "linewidth": 0.9},
        capprops={"color": colour, "linewidth": 0.9}, zorder=2,
    )


def fig2_box_share_by_regime(data: Data) -> Figure:
    a = data.test_a
    fig, ax = new_figure(COLUMN_W, 104, "Box-discount share by tax regime")
    rng = random.Random(JITTER_SEED)
    symbols = list(INDEX_STYLE)
    ticks, labels = [], []
    for group in sorted(a["groups"], key=lambda g: (g["regime"], symbols.index(g["symbol"]))):
        x = (group["regime"] - 1) * 2.5 + symbols.index(group["symbol"])
        shares = [r["share"] for r in a["expiries"]
                  if r["regime"] == group["regime"] and r["s"] == group["symbol"]]
        draw_box(ax, x, shares, side_colour(group["regime"]))
        scatter_index(ax, [x + rng.uniform(-JITTER_HALF_WIDTH, JITTER_HALF_WIDTH) for _ in shares],
                      shares, group["symbol"], size=5)
        ax.text(x, 1.36, f"{group['median_share']:.2f}\n({group['n']})", ha="center", va="bottom",
                linespacing=1.15)
        ticks.append(x)
        labels.append(INDEX_STYLE[group["symbol"]].label.replace(" ", "\n"))
    for regime, text in REGIME_SHORT.items():
        ax.annotate(text, xy=((regime - 1) * 2.5 + 0.5, 0), xycoords=("data", "axes fraction"),
                    xytext=(0, -30), textcoords="offset points", ha="center", va="top", linespacing=1.15)
    ax.annotate("median (n)", xy=(0, 1.36), xycoords=("axes fraction", "data"), xytext=(2, 26),
                textcoords="offset points", ha="left", va="bottom", color=MUTED)
    share_guides(ax)
    ax.set_xticks(ticks, labels)
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.75, 6.75)
    ax.set_ylim(-0.25, 1.8)
    ax.yaxis.set_major_locator(FixedLocator([0, 0.25, 0.5, 0.75, 1.0, 1.25]))
    ax.set_ylabel("Box discount ÷ two tax charges (ratio)")
    handles = index_handles() + [
        Patch(facecolor=to_rgba(OCHRE, 0.12), edgecolor=OCHRE, label="Before: contract-value base"),
        Patch(facecolor=to_rgba(INDIGO, 0.12), edgecolor=INDIGO, label="After: intrinsic-value base"),
    ]
    fig.legend(handles=handles, loc="outside lower center", ncol=2, columnspacing=1.2)
    return fig


# -------------------------------------------------------------- figures 3 and 5


def placebo_footer(outcome: dict[str, Any]) -> str:
    extreme_day = fmt_date(day(outcome["largest_placebo_date"]))
    return (
        f"Placebo p-value = {outcome['p_value']}. {outcome['n_placebos']} placebo break dates;\n"
        f"{outcome['independent_windows']} non-overlapping windows. Most extreme placebo\n"
        f"shift {signed(outcome['largest_placebo'], '.3f')} ({extreme_day})."
    )


def draw_placebo(fig: Figure, ax: Axes, outcome: dict[str, Any], event: date, xlabel: str) -> None:
    """Histogram of placebo shifts with the real shift marked and labelled."""
    values = [shift["v"] for shift in outcome["shifts"]]
    actual = outcome["actual"]
    ax.hist(values, bins=HIST_BINS, color=BAR_GREY, edgecolor="white", linewidth=0.5,
            label="Placebo breaks")
    ax.axvline(actual, color=INK, lw=1.5, label="Real break")
    low, high = min(values + [actual]), max(values + [actual])
    pad = 0.07 * (high - low)
    ax.set_xlim(low - pad, high + pad)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.3)
    real_on_right = actual > statistics.median(values)
    ax.annotate(f"Real break, {fmt_date(event)}\nshift = {signed(actual, '.3f')}",
                xy=(actual, 0.62), xycoords=("data", "axes fraction"),
                xytext=(-5 if real_on_right else 5, 0), textcoords="offset points",
                ha="right" if real_on_right else "left", va="center", linespacing=1.2)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Number of placebo break dates")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
    ax.legend(loc="upper center", ncol=2, columnspacing=1.4, handlelength=1.4)
    fig.supxlabel(placebo_footer(outcome), x=0.012, ha="left", fontsize=TEXT_PT, color=MUTED,
                  linespacing=1.25)


def fig3_placebo_box(data: Data) -> Figure:
    placebo = data.test_a["placebo"]
    window = placebo["window"]
    fig, ax = new_figure(COLUMN_W, 92, "Placebo test: box-discount share")
    draw_placebo(fig, ax, placebo["box_share"], day(data.test_a["event"]),
                 f"Shift in mean share (ratio),\n{window} expiry dates before minus {window} after")
    return fig


def fig5_placebo_open_interest(data: Data) -> Figure:
    placebo = data.test_a["placebo"]
    window = placebo["window"]
    fig, ax = new_figure(COLUMN_W, 92, "Placebo test: open-interest log gap")
    draw_placebo(fig, ax, placebo["oi_log_gap"], day(data.test_a["event"]),
                 f"Shift in mean ln(ITM ÷ OTM) (log points),\n"
                 f"{window} expiry dates before minus {window} after")
    return fig


# ------------------------------------------------------------------- figure 4


def draw_retention_bars(ax: Axes, groups: Sequence[dict[str, Any]]) -> None:
    """In- vs out-of-the-money retention by regime, n-weighted across indices."""
    series = (("oi_itm_mean", -0.2, "In the money", None), ("oi_otm_mean", 0.2, "Out of the money", "////"))
    for position, regime in enumerate(REGIME_SHORT):
        colour = side_colour(regime)
        for key, offset, _, hatch in series:
            value = weighted_group_mean(groups, regime, key)
            ax.bar(position + offset, value, width=0.36, edgecolor=colour, linewidth=0.9,
                   hatch=hatch, facecolor="white" if hatch else colour, zorder=2)
            ax.text(position + offset, value + 0.04, f"{value:.2f}", ha="center", va="bottom")
    ax.axhline(1, color=MUTED, lw=0.6, ls=(0, (1, 2)), zorder=1)
    ax.set_xticks(range(len(REGIME_SHORT)), regime_tick_labels(groups))
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 2.75)
    ax.set_ylabel("Expiry-close OI ÷\nprevious-day OI (ratio)")
    ax.set_title("(a) Mean by regime, weighted by n", loc="left")
    handles = [Patch(facecolor=MUTED, edgecolor=MUTED, label=series[0][2]),
               Patch(facecolor="white", edgecolor=MUTED, hatch="////", label=series[1][2])]
    ax.legend(handles=handles, loc="upper left", handlelength=1.6, borderaxespad=0.2)


def draw_itm_series(ax: Axes, a: dict[str, Any]) -> None:
    """Per-expiry in-the-money retention over time on a log axis."""
    for symbol in INDEX_STYLE:
        rows = [r for r in a["expiries"] if r["s"] == symbol and r["oi_itm"] is not None]
        scatter_index(ax, [num(day(r["d"])) for r in rows], [r["oi_itm"] for r in rows], symbol, size=6)
    ax.set_yscale("log")
    ax.set_ylim(0.015, 30)
    ax.yaxis.set_major_locator(FixedLocator([0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.axhline(1, color=MUTED, lw=0.6, ls=(0, (1, 2)), zorder=1)
    opt_out, event = day(a["opt_out_start"]), day(a["event"])
    event_rule(ax, opt_out, f"{fmt_date(opt_out)}\nopt-out", inside=True)
    event_rule(ax, event, f"{fmt_date(event)}\ntax base changes", inside=True)
    year_axis(ax)
    ax.set_xlabel("Expiry date")
    ax.set_ylabel("Expiry-close OI ÷ previous-\nday OI (ratio, log scale)")
    ax.set_title("(b) In-the-money strikes, per expiry", loc="left")
    ax.legend(handles=index_handles(), loc="lower right", handletextpad=0.3, borderaxespad=0.2)


def fig4_open_interest_retained(data: Data) -> Figure:
    fig, (ax_bars, ax_series) = new_figure(
        COLUMN_W, 150, "Open interest retained at expiry", nrows=2, height_ratios=(1, 1.15)
    )
    draw_retention_bars(ax_bars, data.test_a["groups"])
    draw_itm_series(ax_series, data.test_a)
    return fig


# ------------------------------------------------------------------- figure 6


def fig6_dose(data: Data) -> Figure:
    a = data.test_a
    rows = [r for r in a["expiries"] if r["d"] < a["event"]]
    taxes, boxes = [r["two_taxes"] for r in rows], [r["box"] for r in rows]
    slope, intercept = statistics.linear_regression(taxes, boxes)
    limit = 10 * (int(max(taxes + boxes)) // 10 + 1)
    fig, ax = new_figure(COLUMN_W, 112, "Discount against tax, before the change")
    ax.plot([0, limit], [0, limit], color=INK, lw=0.9, zorder=2)
    ax.plot([0, limit], [0, limit / 2], color=INK, lw=0.9, ls=(0, (5, 3)), zorder=2)
    for symbol in INDEX_STYLE:
        chosen = [r for r in rows if r["s"] == symbol]
        scatter_index(ax, [r["two_taxes"] for r in chosen], [r["box"] for r in chosen], symbol, size=9)
    ends = [min(taxes), max(taxes)]
    ax.plot(ends, [intercept + slope * x for x in ends], color=OCHRE, lw=2.0, zorder=4)
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    ax.set_aspect("equal")
    ax.grid(True, axis="x")
    ax.set_xlabel("Two tax charges (index points)")
    ax.set_ylabel("Box discount (index points)")
    handles = index_handles() + [
        Line2D([], [], color=OCHRE, lw=2.0, label=f"Pooled least-squares fit (slope {slope:.2f})"),
        Line2D([], [], color=INK, lw=0.9, label="Fully capitalised (45°, slope 1)"),
        Line2D([], [], color=INK, lw=0.9, ls=(0, (5, 3)), label="Half capitalised (slope ½)"),
    ]
    fig.legend(handles=handles, loc="outside lower center", ncol=1)
    return fig


# ------------------------------------------------------------------- figure 7


def step_points(entries: Sequence[dict[str, Any]], key: str, end: date) -> tuple[list[float], list[float]]:
    """x, y for a 'post' step line, in percent, extended to ``end``."""
    xs = [num(day(entry["effective_from"])) for entry in entries] + [num(end)]
    ys = [entry[key] * 100 for entry in entries]
    return xs, ys + ys[-1:]


def draw_exercise_steps(ax: Axes, entries: Sequence[dict[str, Any]], end: date) -> list[Line2D]:
    """Exercise rate, coloured by its tax base (contract value vs intrinsic value)."""
    names = {"settlement": ("contract value", OCHRE), "intrinsic": ("intrinsic value", INDIGO)}
    runs = [list(run) for _, run in groupby(entries, key=lambda e: e["option_exercise_base"])]
    handles = []
    for index, run in enumerate(runs):
        base_name, colour = names[run[0]["option_exercise_base"]]
        run_end = day(runs[index + 1][0]["effective_from"]) if index + 1 < len(runs) else end
        xs, ys = step_points(run, "option_exercise", run_end)
        ax.step(xs, ys, where="post", color=colour, lw=2.6, solid_capstyle="butt", zorder=3)
        handles.append(Line2D([], [], color=colour, lw=2.6, label=f"Option exercise (on {base_name})"))
    return handles


def fig7_stt_history(data: Data) -> Figure:
    entries = sorted(data.regimes["stt"], key=lambda e: e["effective_from"])
    end, event = day(data.meta["generated"]), day(data.test_a["event"])
    fig, ax = new_figure(COLUMN_W, 110, "Securities transaction tax rates")
    handles = draw_exercise_steps(ax, entries, end)
    for key, style, label in (("option_sale", "-", "Option sale (on premium)"),
                              ("futures_sale", (0, (4, 2)), "Futures sale (on price)")):
        ax.step(*step_points(entries, key, end), where="post", color=INK, lw=1.1, ls=style, zorder=4)
        handles.append(Line2D([], [], color=INK, lw=1.1, ls=style, label=label))
    at_event = [e for e in entries if e["effective_from"] <= event.isoformat()][-1]["option_exercise"] * 100
    ax.plot(num(event), at_event, marker="o", ms=5, mfc="white", mec=INK, mew=1.0, zorder=5)
    ax.annotate(f"Exercise base changes, {fmt_date(event)}:\ncontract value → intrinsic value",
                xy=(num(event), at_event), xytext=(0.03, 0.97), textcoords="axes fraction",
                ha="left", va="top", linespacing=1.2,
                arrowprops={"arrowstyle": "-", "lw": 0.6, "color": INK, "shrinkB": 4,
                            "relpos": (0.3, 0)})
    ax.set_yscale("log")
    ax.set_ylim(0.007, 0.6)
    ax.yaxis.set_major_locator(FixedLocator([0.01, 0.02, 0.05, 0.1, 0.2]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    ax.yaxis.set_minor_locator(NullLocator())
    year_axis(ax, every=2)
    ax.set_xlabel("Effective date")
    ax.set_ylabel("STT rate (% of its tax base, log scale)")
    fig.legend(handles=handles, loc="outside lower center", ncol=1)
    return fig


# ------------------------------------------------------------------- figure 8


def draw_bounds(ax: Axes, b: dict[str, Any], start: date, end: date) -> list[Line2D]:
    """Both candidate statutory bands as step lines that change at the event."""
    event = day(b["event"])
    xs = [num(start), num(event), num(event), num(end)]
    specs = (("bounds_long_side_untaxed", "Bounds, long side untaxed", BAR_GREY, 2.2, (0, (3, 1.5))),
             ("bounds_long_side_taxed", "Bounds, long side taxed", INK, 0.9, (0, (6, 2, 1, 2))))
    handles = []
    for key, label, colour, width, dashes in specs:
        for edge in (0, 1):
            pre, post = b[key]["pre"][edge], b[key]["post"][edge]
            ax.plot(xs, [pre, pre, post, post], color=colour, lw=width, ls=dashes, zorder=2)
        handles.append(Line2D([], [], color=colour, lw=width, ls=dashes, label=label))
    return handles


def draw_gap_series(ax: Axes, b: dict[str, Any]) -> list[Line2D]:
    event = day(b["event"])
    handles = []
    for period, (colour, marker, word) in PERIOD_STYLE.items():
        rows = [r for r in b["days"] if r["period"] == period]
        ax.plot([num(day(r["d"])) for r in rows], [r["gap"] for r in rows], color=colour, lw=0.6,
                marker=marker, ms=3, mew=0, zorder=3)
        handles.append(Line2D([], [], color=colour, lw=0.6, marker=marker, ms=3.5,
                              label=f"{word} {fmt_date(event)}"))
    ax.axhline(0, color=INK, lw=0.7, zorder=1)
    return handles


def draw_quantile_margin(ax: Axes, quantiles: dict[str, Any]) -> list[Line2D]:
    """Marginal summary: median marker, 20-80 thick bar, 10-90 thin bar."""
    for position, (period, (colour, marker, _)) in enumerate(PERIOD_STYLE.items()):
        q = quantiles[period]
        ax.plot([position] * 2, [q["p10"], q["p90"]], color=colour, lw=0.9, zorder=2)
        ax.plot([position] * 2, [q["p20"], q["p80"]], color=colour, lw=3.6, solid_capstyle="butt", zorder=3)
        ax.plot(position, q["p50"], marker=marker, ms=5.5, mfc="white", mec=colour, mew=1.1, zorder=4)
    ax.set_xlim(-0.5, 1.5)
    ax.set_xticks([0, 1], [style[2] for style in PERIOD_STYLE.values()])
    ax.tick_params(axis="x", length=0)
    ax.tick_params(axis="y", left=False, labelleft=False)
    ax.spines["left"].set_visible(False)
    ax.axhline(0, color=INK, lw=0.7, zorder=1)
    ax.set_title("Quantiles", loc="center")
    return [Line2D([], [], ls="none", marker="o", ms=5, mfc="white", mec=MUTED, mew=1.1, label="Median"),
            Line2D([], [], color=MUTED, lw=3.6, solid_capstyle="butt", label="20th–80th pct."),
            Line2D([], [], color=MUTED, lw=0.9, label="10th–90th pct.")]


def month_label(value: float, _position: int | None) -> str:
    return MONTHS[mdates.num2date(value).month - 1]


def fig8_test_b_gap(data: Data) -> Figure:
    b = data.test_b
    event = day(b["event"])
    stt = {entry["effective_from"]: entry["futures_sale"] for entry in data.regimes["stt"]}
    before = [rate for start, rate in sorted(stt.items()) if start < b["event"]][-1]
    fig, (ax, ax_q) = new_figure(COLUMN_W, 122, "Suggestive evidence: futures–forward gap",
                                 ncols=2, sharey=True, width_ratios=(2.5, 1))
    first, last = (day(b["days"][i]["d"]) for i in (0, -1))
    handles = draw_gap_series(ax, b) + draw_bounds(ax, b, first, last)
    quantile_handles = draw_quantile_margin(ax_q, b["quantiles"])
    event_rule(ax, event, f"{fmt_date(event)}\nfutures tax\n{pct(before)} → {pct(stt[b['event']])}",
               inside=True, ha="right")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(month_label))
    ax.set_xlim(num(first) - 5, num(last) + 5)
    ax.set_ylim(-26, 24)
    ax.set_xlabel(f"Trading day ({MONTHS[first.month - 1]} {first.year} to "
                  f"{MONTHS[last.month - 1]} {last.year})")
    ax.set_ylabel("Future − synthetic forward (index points)")
    fig.legend(handles=handles, loc="outside lower left", handlelength=1.8)
    fig.legend(handles=quantile_handles, loc="outside lower right", handlelength=1.4)
    return fig


# ------------------------------------------------------------------- captions


def group_range(groups: Sequence[dict[str, Any]], key: str, regimes: Sequence[int]) -> str:
    values = [g[key] for g in groups if g["regime"] in regimes and g[key] is not None]
    return f"{min(values):.2f}–{max(values):.2f}"


def sample_text(data: Data) -> str:
    span = data.meta["test_a"]
    return (f"{span['index_expiries']} index-expiries (Bank Nifty and Nifty, "
            f"{fmt_date(day(span['from']))} to {fmt_date(day(span['to']))})")


def placebo_sentence(outcome: dict[str, Any]) -> str:
    extreme_day = fmt_date(day(outcome["largest_placebo_date"]))
    return (
        f"The real shift is {signed(outcome['actual'])}; the most extreme of {outcome['n_placebos']} "
        f"placebo shifts is {signed(outcome['largest_placebo'])} ({extreme_day}); the placebo p-value is "
        f"{outcome['p_value']}, with {outcome['independent_windows']} non-overlapping windows."
    )


def captions_share(data: Data) -> list[str]:
    """Captions for figures 1 to 3 (box-discount share)."""
    a, head, groups = data.test_a, data.test_a["headline"], data.test_a["groups"]
    event, opt_out = fmt_date(day(a["event"])), fmt_date(day(a["opt_out_start"]))
    sample, window = sample_text(data), a["placebo"]["window"]
    return [
        "**Expiry-day box discount as a share of two old tax charges.** "
        f"Each point is one of {sample}; the share is the box discount divided by two exercise-tax "
        f"charges at the old rate ({pct(a['old_rate'])} of the settlement price each). Vertical rules "
        f"mark the start of the do-not-exercise facility ({opt_out}) and the change of the tax base to "
        f"intrinsic value ({event}); dashed segments are the medians before "
        f"({head['median_share_pre']}, n = {head['n_pre']}) and after ({head['median_share_post']}, "
        f"n = {head['n_post']}); the dotted guide is at 0.5 and values above the axis limit are drawn "
        "as carets on the top edge. Takeaway: the share sits near one half while exercise was taxed on "
        "contract value and falls to about zero once the base becomes intrinsic value, with no "
        "comparable break at the opt-out date.",
        "**Distribution of the box-discount share by tax regime and index.** "
        f"Sample: {sample}. Boxes span the quartiles with the median as a heavy line and whiskers to "
        "the last point within 1.5 interquartile ranges; points are individual index-expiries with "
        "fixed-seed horizontal jitter; above each box are the group median and, in brackets, the "
        "number of index-expiries. Takeaway: group medians are "
        f"{group_range(groups, 'median_share', (1, 2))} in the two contract-value regimes, with or "
        f"without the opt-out facility, and {group_range(groups, 'median_share', (3,))} under the "
        "intrinsic-value base.",
        "**Placebo test for the box-discount share.** "
        f"Histogram of shifts in the mean share ({window} expiry dates before minus {window} after) at "
        f"placebo break dates inside the sample of {sample}, with the shift at the real break "
        f"({event}) marked. {placebo_sentence(a['placebo']['box_share'])} Takeaway: no placebo break "
        "produces a shift close to the real one, although the few non-overlapping windows limit how "
        "much independent evidence the p-value carries.",
    ]


def captions_retention_dose(data: Data) -> list[str]:
    """Captions for figures 4 to 6 (open interest and the dose plot)."""
    a, head, groups = data.test_a, data.test_a["headline"], data.test_a["groups"]
    event, window = fmt_date(day(a["event"])), a["placebo"]["window"]
    return [
        "**Open interest retained at the expiry close.** "
        "Retention is open interest at the expiry close divided by the previous day's open interest; "
        f"sample: {sample_text(data)}. Panel (a): means by regime for in-the-money (solid) and "
        "out-of-the-money (hatched) strikes, pooling the two indices with weights n from the group "
        "table. Panel (b): in-the-money retention per index-expiry on a log scale; the dotted guide is "
        "at 1. Takeaway: group-mean in-the-money retention rises from "
        f"{group_range(groups, 'oi_itm_mean', (1, 2))} before {event} to "
        f"{group_range(groups, 'oi_itm_mean', (3,))} after, while out-of-the-money retention stays in "
        f"the range {group_range(groups, 'oi_otm_mean', (1, 2, 3))} throughout.",
        "**Placebo test for the open-interest log gap.** "
        "As Figure 3, for the shift in the mean of ln(in-the-money retention ÷ out-of-the-money "
        f"retention), {window} expiry dates before minus {window} after. "
        f"{placebo_sentence(a['placebo']['oi_log_gap'])} Takeaway: the fall in the log gap at {event} "
        "lies outside every placebo shift, subject to the same caveat about non-overlapping windows.",
        "**Box discount against the tax charge, before the change.** "
        f"Each point is one of the {head['n_pre']} index-expiries before {event} (Bank Nifty and "
        "Nifty): the box discount in index points against two exercise-tax charges in index points. "
        "The thick line is a pooled least-squares fit over both indices; the solid thin line is the "
        "45-degree line on which the two charges are fully capitalised in the discount and the dashed "
        "line has half that slope. Takeaway: the discount rises with the tax charge along roughly the "
        f"half-slope line (mean share {head['mean_share_pre']}), and the share of pre-change expiries "
        f"with a positive discount is {head['share_positive_pre']}.",
    ]


def caption_stt(data: Data) -> str:
    stt = sorted(data.regimes["stt"], key=lambda e: e["effective_from"])
    event = data.test_a["event"]
    before = [e for e in stt if e["effective_from"] < event][-1]["option_exercise"]
    after = [e for e in stt if e["effective_from"] <= event][-1]["option_exercise"]
    return (
        "**Securities transaction tax (STT) rates on index derivatives.** "
        f"Step lines show the rates recorded in the regime table from "
        f"{fmt_date(day(stt[0]['effective_from']))}: option sale (on premium), futures sale (on price) "
        "and option exercise, on a log scale; the exercise line changes colour where its base changes "
        f"from contract (settlement) value to intrinsic value on {fmt_date(day(event))}. Takeaway: that "
        f"change altered the base of the exercise tax, not its rate ({pct(before)} before, "
        f"{pct(after)} after), whereas the {fmt_date(day(stt[-1]['effective_from']))} step raised the "
        f"futures-sale rate from {pct(stt[-2]['futures_sale'])} to {pct(stt[-1]['futures_sale'])}."
    )


def caption_test_b(data: Data) -> str:
    b, span = data.test_b, data.meta["test_b"]
    pre, post, shift = b["quantiles"]["pre"], b["quantiles"]["post"], b["shift"]
    last_pre = [r["d"] for r in b["days"] if r["period"] == "pre"][-1]
    first_post = [r["d"] for r in b["days"] if r["period"] == "post"][0]
    same_upper = all(b["bounds_long_side_untaxed"][p][1] == b["bounds_long_side_taxed"][p][1]
                     for p in ("pre", "post"))
    upper_note = " (the two sets share the upper bound)" if same_upper else ""
    return (
        "**Suggestive evidence: Nifty future minus option-implied synthetic forward around "
        f"{fmt_date(day(b['event']))}.** Daily gap in index points for {span['days']} trading days "
        f"({fmt_date(day(span['from']))} to {fmt_date(day(span['to']))}; {pre['n']} before and "
        f"{post['n']} after, with no observations between {fmt_date(day(last_pre))} and "
        f"{fmt_date(day(first_post))}). Step lines are two candidate sets of statutory bounds, with "
        f"the long side untaxed or taxed{upper_note}, evaluated at a reference index level of "
        f"{b['reference_level']}; the right panel shows the median, 20th–80th and 10th–90th "
        f"percentiles of each period. The median gap moves from {signed(pre['p50'])} to "
        f"{signed(post['p50'])} (shift {signed(shift['p50'])}), the 20th percentile shifts by "
        f"{signed(shift['p20'])} and the 80th by {signed(shift['p80'])}. Takeaway: the lower tail of "
        "the gap widens after the futures-tax rise while the upper tail barely moves, which is "
        "consistent with a wider lower bound but, on a short sample with a break in coverage, is "
        "suggestive rather than a test."
    )


def write_captions(data: Data, out_dir: Path) -> Path:
    captions = captions_share(data) + captions_retention_dose(data)
    captions += [caption_stt(data), caption_test_b(data)]
    lines = ["# Figure captions", ""]
    for number, caption in enumerate(captions, start=1):
        lines += [f"{number}. {caption.replace('**', f'**Figure {number}. ', 1)}", ""]
    source = data.meta.get("source", "source not recorded in meta.json")
    lines += [f"Source for all figures: derived statistics in the project data files; {source}.", ""]
    path = out_dir / "captions.md"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return path


# ----------------------------------------------------------------------- main

FIGURES: dict[str, Callable[[Data], Figure]] = {
    "fig1_box_share_timeseries": fig1_box_share_timeseries,
    "fig2_box_share_by_regime": fig2_box_share_by_regime,
    "fig3_placebo_box": fig3_placebo_box,
    "fig4_open_interest_retained": fig4_open_interest_retained,
    "fig5_placebo_open_interest": fig5_placebo_open_interest,
    "fig6_dose": fig6_dose,
    "fig7_stt_history": fig7_stt_history,
    "fig8_test_b_gap": fig8_test_b_gap,
}


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make the FrictionBand report figures.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR,
                        help="folder with test_a.json, test_b.json, regimes.json and meta.json")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR,
                        help="folder for the PNG, SVG and captions.md outputs")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        data = load_data(args.data_dir)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        apply_style()
        written: list[Path] = []
        for stem, build in FIGURES.items():
            written += save_figure(build(data), args.out_dir, stem)
        written.append(write_captions(data, args.out_dir))
    except (OSError, ValueError, KeyError, IndexError) as exc:
        print(f"make_figures: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
