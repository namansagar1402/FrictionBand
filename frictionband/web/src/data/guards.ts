/**
 * Runtime shape checks for the four data files. Each parser takes the parsed
 * JSON (unknown) and returns a typed value, or throws a DataShapeError that
 * names the file and the exact path that is wrong.
 */
import {
  asObject, at, fail, isoDate, list, num, numOrNull, obj, oneOf, pair, str,
  type Ctx, type Json,
} from "./check";
import type {
  BoundsByPeriod, DatedEntry, DatedValue, ExpiryRow, GapDay, GroupRow, Meta, PerInstrumentEntry,
  PlaceboOutcome, QuantileRow, Regimes, SingleRateEntry, SttEntry, TestA, TestB,
} from "./types";

const SYMBOLS = ["BANKNIFTY", "NIFTY"] as const;
const REGIME_IDS = [1, 2, 3] as const;
const STATUSES = ["verified", "secondary", "unverified"] as const;
const PERIODS = ["pre", "post"] as const;

function readExpiry(row: Json, ctx: Ctx): ExpiryRow {
  return {
    d: isoDate(row, "d", ctx),
    s: oneOf(row, "s", SYMBOLS, ctx),
    regime: oneOf(row, "regime", REGIME_IDS, ctx),
    spot: num(row, "spot", ctx),
    two_taxes: num(row, "two_taxes", ctx),
    box: num(row, "box", ctx),
    share: num(row, "share", ctx),
    oi_itm: numOrNull(row, "oi_itm", ctx),
    oi_otm: numOrNull(row, "oi_otm", ctx),
  };
}

function readGroup(row: Json, ctx: Ctx): GroupRow {
  return {
    regime: oneOf(row, "regime", REGIME_IDS, ctx),
    regime_label: str(row, "regime_label", ctx),
    symbol: oneOf(row, "symbol", SYMBOLS, ctx),
    n: num(row, "n", ctx),
    mean_share: num(row, "mean_share", ctx),
    median_share: num(row, "median_share", ctx),
    share_positive: num(row, "share_positive", ctx),
    mean_box: num(row, "mean_box", ctx),
    median_box: num(row, "median_box", ctx),
    oi_itm_mean: numOrNull(row, "oi_itm_mean", ctx),
    oi_otm_mean: numOrNull(row, "oi_otm_mean", ctx),
  };
}

function readDatedValue(row: Json, ctx: Ctx): DatedValue {
  return { d: isoDate(row, "d", ctx), v: num(row, "v", ctx) };
}

function readPlacebo(parent: Json, key: string, ctx: Ctx): PlaceboOutcome {
  const here = at(ctx, key);
  const block = obj(parent, key, ctx);
  return {
    actual: num(block, "actual", here),
    p_value: num(block, "p_value", here),
    n_placebos: num(block, "n_placebos", here),
    independent_windows: num(block, "independent_windows", here),
    largest_placebo: num(block, "largest_placebo", here),
    largest_placebo_date: isoDate(block, "largest_placebo_date", here),
    shifts: list(block, "shifts", here, readDatedValue),
  };
}

export function parseTestA(raw: unknown, file = "test_a.json"): TestA {
  const ctx: Ctx = { file, path: "" };
  const root = asObject(raw, ctx);
  const labels = obj(root, "regime_labels", ctx);
  const labelCtx = at(ctx, "regime_labels");
  const headline = obj(root, "headline", ctx);
  const headCtx = at(ctx, "headline");
  const placebo = obj(root, "placebo", ctx);
  const placeboCtx = at(ctx, "placebo");
  return {
    event: isoDate(root, "event", ctx),
    opt_out_start: isoDate(root, "opt_out_start", ctx),
    old_rate: num(root, "old_rate", ctx),
    regime_labels: {
      "1": str(labels, "1", labelCtx),
      "2": str(labels, "2", labelCtx),
      "3": str(labels, "3", labelCtx),
    },
    headline: {
      n_pre: num(headline, "n_pre", headCtx),
      n_post: num(headline, "n_post", headCtx),
      mean_share_pre: num(headline, "mean_share_pre", headCtx),
      median_share_pre: num(headline, "median_share_pre", headCtx),
      mean_share_post: num(headline, "mean_share_post", headCtx),
      median_share_post: num(headline, "median_share_post", headCtx),
      share_positive_pre: num(headline, "share_positive_pre", headCtx),
    },
    groups: list(root, "groups", ctx, readGroup),
    placebo: {
      window: num(placebo, "window", placeboCtx),
      box_share: readPlacebo(placebo, "box_share", placeboCtx),
      oi_log_gap: readPlacebo(placebo, "oi_log_gap", placeboCtx),
    },
    expiries: list(root, "expiries", ctx, readExpiry),
  };
}

function readBounds(parent: Json, key: string, ctx: Ctx): BoundsByPeriod {
  const here = at(ctx, key);
  const block = obj(parent, key, ctx);
  return { pre: pair(block, "pre", here), post: pair(block, "post", here) };
}

function readQuantiles(parent: Json, key: string, ctx: Ctx): QuantileRow {
  const here = at(ctx, key);
  const block = obj(parent, key, ctx);
  return {
    n: num(block, "n", here),
    mean: num(block, "mean", here),
    p10: num(block, "p10", here),
    p20: num(block, "p20", here),
    p50: num(block, "p50", here),
    p80: num(block, "p80", here),
    p90: num(block, "p90", here),
  };
}

function readGapDay(row: Json, ctx: Ctx): GapDay {
  return {
    d: isoDate(row, "d", ctx),
    period: oneOf(row, "period", PERIODS, ctx),
    expiry: isoDate(row, "expiry", ctx),
    dte: num(row, "dte", ctx),
    gap: num(row, "gap", ctx),
    iqr: num(row, "iqr", ctx),
    fut_units: num(row, "fut_units", ctx),
    opt_units: num(row, "opt_units", ctx),
  };
}

export function parseTestB(raw: unknown, file = "test_b.json"): TestB {
  const ctx: Ctx = { file, path: "" };
  const root = asObject(raw, ctx);
  const quantiles = obj(root, "quantiles", ctx);
  const quantCtx = at(ctx, "quantiles");
  const shift = obj(root, "shift", ctx);
  const shiftCtx = at(ctx, "shift");
  return {
    event: isoDate(root, "event", ctx),
    reference_level: num(root, "reference_level", ctx),
    annual_rate: num(root, "annual_rate", ctx),
    bounds_long_side_untaxed: readBounds(root, "bounds_long_side_untaxed", ctx),
    bounds_long_side_taxed: readBounds(root, "bounds_long_side_taxed", ctx),
    quantiles: {
      pre: readQuantiles(quantiles, "pre", quantCtx),
      post: readQuantiles(quantiles, "post", quantCtx),
    },
    shift: {
      p20: num(shift, "p20", shiftCtx),
      p50: num(shift, "p50", shiftCtx),
      p80: num(shift, "p80", shiftCtx),
    },
    days: list(root, "days", ctx, readGapDay),
  };
}

function readDated(row: Json, ctx: Ctx): DatedEntry {
  return {
    effective_from: isoDate(row, "effective_from", ctx),
    status: oneOf(row, "status", STATUSES, ctx),
    source: str(row, "source", ctx),
  };
}

function readStt(row: Json, ctx: Ctx): SttEntry {
  return {
    ...readDated(row, ctx),
    option_sale: num(row, "option_sale", ctx),
    option_exercise: num(row, "option_exercise", ctx),
    option_exercise_base: oneOf(row, "option_exercise_base", ["settlement", "intrinsic"] as const, ctx),
    futures_sale: num(row, "futures_sale", ctx),
  };
}

function readPerInstrument(row: Json, ctx: Ctx): PerInstrumentEntry {
  return { ...readDated(row, ctx), futures: num(row, "futures", ctx), options: num(row, "options", ctx) };
}

function readSingleRate(row: Json, ctx: Ctx): SingleRateEntry {
  return { ...readDated(row, ctx), rate: num(row, "rate", ctx) };
}

/** A series must start on coverage_from and be in strictly increasing date order. */
function series<T extends DatedEntry>(
  root: Json, key: string, ctx: Ctx, read: (row: Json, rowCtx: Ctx) => T, coverageFrom: string,
): T[] {
  const entries = list(root, key, ctx, read);
  const here = at(ctx, key);
  if (entries[0]?.effective_from !== coverageFrom) {
    fail(here, `first entry must start on coverage_from (${coverageFrom})`);
  }
  entries.forEach((entry, index) => {
    const previous = entries[index - 1];
    if (previous && entry.effective_from <= previous.effective_from) {
      fail(at(here, index), `effective_from ${entry.effective_from} is not after ${previous.effective_from}`);
    }
  });
  return entries;
}

export function parseRegimes(raw: unknown, file = "regimes.json"): Regimes {
  const ctx: Ctx = { file, path: "" };
  const root = asObject(raw, ctx);
  const coverageFrom = isoDate(root, "coverage_from", ctx);
  return {
    schema_version: num(root, "schema_version", ctx),
    market: str(root, "market", ctx),
    coverage_from: coverageFrom,
    stt: series(root, "stt", ctx, readStt, coverageFrom),
    exchange_charge: series(root, "exchange_charge", ctx, readPerInstrument, coverageFrom),
    ipft: series(root, "ipft", ctx, readPerInstrument, coverageFrom),
    sebi_fee: series(root, "sebi_fee", ctx, readSingleRate, coverageFrom),
    stamp_duty: series(root, "stamp_duty", ctx, readPerInstrument, coverageFrom),
    gst: series(root, "gst", ctx, readSingleRate, coverageFrom),
  };
}

export function parseMeta(raw: unknown, file = "meta.json"): Meta {
  const ctx: Ctx = { file, path: "" };
  const root = asObject(raw, ctx);
  const a = obj(root, "test_a", ctx);
  const aCtx = at(ctx, "test_a");
  const b = obj(root, "test_b", ctx);
  const bCtx = at(ctx, "test_b");
  return {
    generated: isoDate(root, "generated", ctx),
    source: str(root, "source", ctx),
    test_a: { from: isoDate(a, "from", aCtx), to: isoDate(a, "to", aCtx), index_expiries: num(a, "index_expiries", aCtx) },
    test_b: { from: isoDate(b, "from", bCtx), to: isoDate(b, "to", bCtx), days: num(b, "days", bCtx) },
    notice: str(root, "notice", ctx),
  };
}
