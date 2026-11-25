/**
 * Statutory cost of one order in NSE index derivatives, driven entirely by
 * regimes.json. Pure functions: no I/O, no clock, no rounding.
 *
 * Each series in the file is a dated list; an entry applies from its
 * effective_from date until the next entry of the same series.
 */
import type {
  DatedEntry, ExerciseBase, PerInstrumentEntry, Regimes, SeriesKey, SingleRateEntry, SttEntry,
} from "../data/types";
import { addDays, isIsoDate } from "./dates";

export type Instrument = "option" | "future";
export type Side = "buy" | "sell" | "exercise";
export type OptionType = "call" | "put";
export type LineKey = "brokerage" | "stt" | "exchange" | "sebi" | "ipft" | "stamp" | "gst";

export interface ExerciseTerms {
  readonly settlement: number;
  readonly strike: number;
  readonly optionType: OptionType;
}

export interface CostInput {
  readonly date: string;
  readonly instrument: Instrument;
  readonly side: Side;
  /** Premium per unit for an option, traded price for a future. Not used on exercise. */
  readonly price: number;
  /** Units: lot size x lots. */
  readonly quantity: number;
  /** Flat brokerage for the order, in rupees. */
  readonly brokerage: number;
  /** Required when side is "exercise". */
  readonly exercise?: ExerciseTerms;
}

export interface CostLine {
  readonly key: LineKey;
  readonly label: string;
  /** Fraction applied to base; null for brokerage, which is a flat amount. */
  readonly rate: number | null;
  readonly base: number;
  readonly baseLabel: string;
  readonly amount: number;
}

export interface RegimeSnapshot {
  readonly date: string;
  readonly stt: SttEntry;
  readonly exchange_charge: PerInstrumentEntry;
  readonly ipft: PerInstrumentEntry;
  readonly sebi_fee: SingleRateEntry;
  readonly stamp_duty: PerInstrumentEntry;
  readonly gst: SingleRateEntry;
}

export interface CostBreakdown {
  readonly input: CostInput;
  readonly regime: RegimeSnapshot;
  readonly turnover: number;
  readonly lines: readonly CostLine[];
  readonly total: number;
  readonly totalExcludingStt: number;
}

export const SERIES_KEYS: readonly SeriesKey[] = [
  "stt", "exchange_charge", "sebi_fee", "ipft", "stamp_duty", "gst",
];

/** The entry of one series in force on a date. Throws if the date precedes the series. */
export function entryOn<T extends DatedEntry>(series: readonly T[], date: string): T {
  if (!isIsoDate(date)) throw new RangeError(`Date must be written as YYYY-MM-DD, got "${date}".`);
  const inForce = series.filter((entry) => entry.effective_from <= date).at(-1);
  if (!inForce) {
    const first = series[0]?.effective_from ?? "the start of the table";
    throw new RangeError(`${date} is before the regime table begins (${first}).`);
  }
  return inForce;
}

export function regimeOn(regimes: Regimes, date: string): RegimeSnapshot {
  return {
    date,
    stt: entryOn(regimes.stt, date),
    exchange_charge: entryOn(regimes.exchange_charge, date),
    ipft: entryOn(regimes.ipft, date),
    sebi_fee: entryOn(regimes.sebi_fee, date),
    stamp_duty: entryOn(regimes.stamp_duty, date),
    gst: entryOn(regimes.gst, date),
  };
}

export function intrinsicValue(terms: ExerciseTerms): number {
  const signed = terms.optionType === "call" ? terms.settlement - terms.strike : terms.strike - terms.settlement;
  return Math.max(signed, 0);
}

function requireAmount(name: string, value: number): void {
  if (!Number.isFinite(value) || value < 0) {
    throw new RangeError(`${name} must be a number that is zero or more.`);
  }
}

function validate(input: CostInput): void {
  requireAmount("Price", input.price);
  requireAmount("Quantity", input.quantity);
  requireAmount("Brokerage", input.brokerage);
  if (input.side !== "exercise") return;
  if (input.instrument === "future") {
    throw new RangeError("A future is not exercised; choose buy or sell.");
  }
  if (!input.exercise) throw new RangeError("Exercise needs a settlement price, a strike and call or put.");
  requireAmount("Settlement price", input.exercise.settlement);
  requireAmount("Strike", input.exercise.strike);
}

interface Charge {
  readonly rate: number;
  readonly base: number;
  readonly baseLabel: string;
}

/** Securities Transaction Tax: seller on a sale, buyer on exercise of an in-the-money option. */
function sttCharge(stt: SttEntry, input: CostInput, turnover: number): Charge {
  if (input.side === "buy") return { rate: 0, base: turnover, baseLabel: "buyer pays none" };
  if (input.side === "sell") {
    return input.instrument === "option"
      ? { rate: stt.option_sale, base: turnover, baseLabel: "premium turnover" }
      : { rate: stt.futures_sale, base: turnover, baseLabel: "traded value" };
  }
  const terms = input.exercise as ExerciseTerms;
  const intrinsic = intrinsicValue(terms);
  if (intrinsic === 0) return { rate: stt.option_exercise, base: 0, baseLabel: "out of the money: not exercised" };
  return stt.option_exercise_base === "settlement"
    ? { rate: stt.option_exercise, base: terms.settlement * input.quantity, baseLabel: "settlement price x quantity" }
    : { rate: stt.option_exercise, base: intrinsic * input.quantity, baseLabel: "intrinsic value x quantity" };
}

function line(key: LineKey, label: string, charge: Charge): CostLine {
  return { key, label, rate: charge.rate, base: charge.base, baseLabel: charge.baseLabel, amount: charge.rate * charge.base };
}

export function computeCosts(regimes: Regimes, input: CostInput): CostBreakdown {
  validate(input);
  const regime = regimeOn(regimes, input.date);
  const traded = input.side !== "exercise";
  const turnover = traded ? input.price * input.quantity : 0;
  const field = input.instrument === "option" ? "options" : "futures";
  const tradedBase = traded ? "turnover" : "none on exercise";
  const stampBase = input.side === "buy" ? turnover : 0;

  const stt = line("stt", "Securities Transaction Tax", sttCharge(regime.stt, input, turnover));
  const exchange = line("exchange", "Exchange transaction charge",
    { rate: regime.exchange_charge[field], base: turnover, baseLabel: tradedBase });
  const sebi = line("sebi", "SEBI turnover fee",
    { rate: regime.sebi_fee.rate, base: turnover, baseLabel: tradedBase });
  const ipft = line("ipft", "Investor-protection levy",
    { rate: regime.ipft[field], base: turnover, baseLabel: tradedBase });
  const stamp = line("stamp", "Stamp duty",
    { rate: regime.stamp_duty[field], base: stampBase, baseLabel: input.side === "buy" ? "turnover" : "buyer only" });
  const brokerage: CostLine = {
    key: "brokerage", label: "Brokerage", rate: null, base: input.brokerage, baseLabel: "flat, as entered", amount: input.brokerage,
  };
  const gst = line("gst", "GST", {
    rate: regime.gst.rate,
    base: input.brokerage + exchange.amount + sebi.amount + ipft.amount,
    baseLabel: "brokerage + exchange + SEBI + levy",
  });

  const lines = [brokerage, stt, exchange, sebi, ipft, stamp, gst];
  const total = lines.reduce((sum, item) => sum + item.amount, 0);
  return { input, regime, turnover, lines, total, totalExcludingStt: total - stt.amount };
}

/** Every date on which at least one series changes, after the table's first day. */
export function changeDates(regimes: Regimes): string[] {
  const all = SERIES_KEYS.flatMap((key) => regimes[key].map((entry) => entry.effective_from));
  return [...new Set(all)].filter((date) => date > regimes.coverage_from).sort();
}

/** Last day of the regime that preceded the one in force on `date`, or null if none. */
export function previousRegimeDate(regimes: Regimes, date: string): string | null {
  const latestChange = changeDates(regimes).filter((change) => change <= date).at(-1);
  return latestChange ? addDays(latestChange, -1) : null;
}

export function changedSeries(regimes: Regimes, earlier: string, later: string): SeriesKey[] {
  return SERIES_KEYS.filter(
    (key) => entryOn<DatedEntry>(regimes[key], earlier) !== entryOn<DatedEntry>(regimes[key], later),
  );
}

export interface ComparedLine {
  readonly key: LineKey;
  readonly label: string;
  readonly before: number;
  readonly after: number;
  readonly delta: number;
  readonly changed: boolean;
}

export interface RegimeComparison {
  readonly previousDate: string;
  readonly changeDate: string;
  readonly changedSeries: readonly SeriesKey[];
  readonly before: CostBreakdown;
  readonly after: CostBreakdown;
  readonly lines: readonly ComparedLine[];
}

const CHANGE_TOLERANCE = 1e-12;

/** The same order priced on the last day of the previous regime, line by line. */
export function compareWithPreviousRegime(regimes: Regimes, input: CostInput): RegimeComparison | null {
  const previousDate = previousRegimeDate(regimes, input.date);
  if (!previousDate) return null;
  const after = computeCosts(regimes, input);
  const before = computeCosts(regimes, { ...input, date: previousDate });
  const lines = after.lines.map((current, index): ComparedLine => {
    const earlier = before.lines[index]?.amount ?? 0;
    const delta = current.amount - earlier;
    return {
      key: current.key, label: current.label, before: earlier, after: current.amount, delta,
      changed: Math.abs(delta) > CHANGE_TOLERANCE,
    };
  });
  return {
    previousDate, changeDate: addDays(previousDate, 1),
    changedSeries: changedSeries(regimes, previousDate, input.date), before, after, lines,
  };
}

export interface ExerciseChoice {
  readonly base: ExerciseBase;
  readonly rate: number;
  /** All amounts are per unit of the index. */
  readonly intrinsic: number;
  readonly taxIfExercised: number;
  readonly netIfExercised: number;
  readonly taxIfSoldAtIntrinsic: number;
  readonly taxExceedsIntrinsic: boolean;
}

/** Exercise an expiring option, or sell it first? Per unit, taxes only. */
export function exerciseOrSell(regimes: Regimes, query: ExerciseTerms & { readonly date: string }): ExerciseChoice {
  requireAmount("Index level", query.settlement);
  requireAmount("Strike", query.strike);
  const stt = entryOn(regimes.stt, query.date);
  const intrinsic = intrinsicValue(query);
  const taxed = intrinsic > 0;
  const exerciseBase = stt.option_exercise_base === "settlement" ? query.settlement : intrinsic;
  const taxIfExercised = taxed ? stt.option_exercise * exerciseBase : 0;
  return {
    base: stt.option_exercise_base,
    rate: stt.option_exercise,
    intrinsic,
    taxIfExercised,
    netIfExercised: intrinsic - taxIfExercised,
    taxIfSoldAtIntrinsic: stt.option_sale * intrinsic,
    taxExceedsIntrinsic: taxed && taxIfExercised > intrinsic,
  };
}
