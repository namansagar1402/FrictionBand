import type { Regimes } from "../../data/types";
import {
  compareWithPreviousRegime, computeCosts, type CostBreakdown, type CostInput, type Instrument,
  type OptionType, type RegimeComparison, type Side,
} from "../../lib/costs";

/** Calculator inputs as typed. Numbers stay text until the moment they are used. */
export interface CalcForm {
  readonly date: string;
  readonly instrument: Instrument;
  readonly side: Side;
  readonly price: string;
  readonly lotSize: string;
  readonly lots: string;
  readonly brokerage: string;
  readonly settlement: string;
  readonly strike: string;
  readonly optionType: OptionType;
}

export function defaultForm(date: string): CalcForm {
  return {
    date, instrument: "option", side: "sell", price: "150", lotSize: "65", lots: "1", brokerage: "20",
    settlement: "25000", strike: "24900", optionType: "call",
  };
}

/** Empty text is "not a number", so an emptied field is reported instead of being priced as zero. */
export function toNumber(text: string): number {
  return text.trim() === "" ? Number.NaN : Number(text);
}

export function toCostInput(form: CalcForm): CostInput {
  const exercising = form.side === "exercise";
  return {
    date: form.date, instrument: form.instrument, side: form.side,
    price: exercising ? 0 : toNumber(form.price),
    quantity: toNumber(form.lotSize) * toNumber(form.lots),
    brokerage: toNumber(form.brokerage),
    exercise: exercising
      ? { settlement: toNumber(form.settlement), strike: toNumber(form.strike), optionType: form.optionType }
      : undefined,
  };
}

export type CalcResult =
  | { readonly ok: true; readonly breakdown: CostBreakdown; readonly comparison: RegimeComparison | null }
  | { readonly ok: false; readonly message: string };

/** Price the order, or say in words why it cannot be priced. */
export function evaluate(regimes: Regimes, form: CalcForm): CalcResult {
  try {
    const input = toCostInput(form);
    return { ok: true, breakdown: computeCosts(regimes, input), comparison: compareWithPreviousRegime(regimes, input) };
  } catch (cause) {
    if (cause instanceof RangeError) return { ok: false, message: cause.message };
    throw cause;
  }
}
