/** Shapes of the four files in public/data. Guards in guards.ts enforce them at runtime. */

export type IndexSymbol = "BANKNIFTY" | "NIFTY";
export type RegimeId = 1 | 2 | 3;
export type SourceStatus = "verified" | "secondary" | "unverified";
export type ExerciseBase = "settlement" | "intrinsic";
export type Period = "pre" | "post";

// ---------------------------------------------------------------- test_a.json

export interface ExpiryRow {
  readonly d: string;
  readonly s: IndexSymbol;
  readonly regime: RegimeId;
  readonly spot: number;
  readonly two_taxes: number;
  readonly box: number;
  readonly share: number;
  readonly oi_itm: number | null;
  readonly oi_otm: number | null;
}

export interface GroupRow {
  readonly regime: RegimeId;
  readonly regime_label: string;
  readonly symbol: IndexSymbol;
  readonly n: number;
  readonly mean_share: number;
  readonly median_share: number;
  readonly share_positive: number;
  readonly mean_box: number;
  readonly median_box: number;
  readonly oi_itm_mean: number | null;
  readonly oi_otm_mean: number | null;
}

export interface DatedValue {
  readonly d: string;
  readonly v: number;
}

export interface PlaceboOutcome {
  readonly actual: number;
  readonly p_value: number;
  readonly n_placebos: number;
  readonly independent_windows: number;
  readonly largest_placebo: number;
  readonly largest_placebo_date: string;
  readonly shifts: readonly DatedValue[];
}

export interface TestAHeadline {
  readonly n_pre: number;
  readonly n_post: number;
  readonly mean_share_pre: number;
  readonly median_share_pre: number;
  readonly mean_share_post: number;
  readonly median_share_post: number;
  readonly share_positive_pre: number;
}

export interface TestA {
  readonly event: string;
  readonly opt_out_start: string;
  readonly old_rate: number;
  readonly regime_labels: Readonly<Record<"1" | "2" | "3", string>>;
  readonly headline: TestAHeadline;
  readonly groups: readonly GroupRow[];
  readonly placebo: {
    readonly window: number;
    readonly box_share: PlaceboOutcome;
    readonly oi_log_gap: PlaceboOutcome;
  };
  readonly expiries: readonly ExpiryRow[];
}

// ---------------------------------------------------------------- test_b.json

export type Bounds = readonly [lower: number, upper: number];

export interface BoundsByPeriod {
  readonly pre: Bounds;
  readonly post: Bounds;
}

export interface QuantileRow {
  readonly n: number;
  readonly mean: number;
  readonly p10: number;
  readonly p20: number;
  readonly p50: number;
  readonly p80: number;
  readonly p90: number;
}

export interface GapDay {
  readonly d: string;
  readonly period: Period;
  readonly expiry: string;
  readonly dte: number;
  readonly gap: number;
  readonly iqr: number;
  readonly fut_units: number;
  readonly opt_units: number;
}

export interface TestB {
  readonly event: string;
  readonly reference_level: number;
  readonly annual_rate: number;
  readonly bounds_long_side_untaxed: BoundsByPeriod;
  readonly bounds_long_side_taxed: BoundsByPeriod;
  readonly quantiles: Readonly<Record<Period, QuantileRow>>;
  readonly shift: { readonly p20: number; readonly p50: number; readonly p80: number };
  readonly days: readonly GapDay[];
}

// --------------------------------------------------------------- regimes.json

export interface DatedEntry {
  readonly effective_from: string;
  readonly status: SourceStatus;
  readonly source: string;
}

export interface SttEntry extends DatedEntry {
  readonly option_sale: number;
  readonly option_exercise: number;
  readonly option_exercise_base: ExerciseBase;
  readonly futures_sale: number;
}

export interface PerInstrumentEntry extends DatedEntry {
  readonly futures: number;
  readonly options: number;
}

export interface SingleRateEntry extends DatedEntry {
  readonly rate: number;
}

export interface Regimes {
  readonly schema_version: number;
  readonly market: string;
  readonly coverage_from: string;
  readonly stt: readonly SttEntry[];
  readonly exchange_charge: readonly PerInstrumentEntry[];
  readonly ipft: readonly PerInstrumentEntry[];
  readonly sebi_fee: readonly SingleRateEntry[];
  readonly stamp_duty: readonly PerInstrumentEntry[];
  readonly gst: readonly SingleRateEntry[];
}

export type SeriesKey = "stt" | "exchange_charge" | "ipft" | "sebi_fee" | "stamp_duty" | "gst";

// ------------------------------------------------------------------ meta.json

export interface Meta {
  readonly generated: string;
  readonly source: string;
  readonly test_a: { readonly from: string; readonly to: string; readonly index_expiries: number };
  readonly test_b: { readonly from: string; readonly to: string; readonly days: number };
  readonly notice: string;
}

export interface SiteData {
  readonly testA: TestA;
  readonly testB: TestB;
  readonly regimes: Regimes;
  readonly meta: Meta;
}
