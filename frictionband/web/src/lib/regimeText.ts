/** Plain-language names and one-line rate summaries for rows of regimes.json. */
import type { PerInstrumentEntry, Regimes, SeriesKey, SingleRateEntry, SttEntry } from "../data/types";
import { formatRate } from "./format";

export const SERIES_LABEL: Readonly<Record<SeriesKey, string>> = {
  stt: "Securities Transaction Tax",
  exchange_charge: "Exchange transaction charge",
  sebi_fee: "SEBI turnover fee",
  ipft: "Investor-protection levy",
  stamp_duty: "Stamp duty",
  gst: "GST",
};

export const SERIES_WHO_PAYS: Readonly<Record<SeriesKey, string>> = {
  stt: "seller on a sale; buyer on exercise",
  exchange_charge: "both sides",
  sebi_fee: "both sides",
  ipft: "both sides",
  stamp_duty: "buyer only",
  gst: "on brokerage, exchange charge, SEBI fee and levy",
};

function describeStt(entry: SttEntry): string {
  const base = entry.option_exercise_base === "settlement" ? "full contract value" : "intrinsic value";
  return [
    `option sale ${formatRate(entry.option_sale)} of premium`,
    `exercise ${formatRate(entry.option_exercise)} of ${base}`,
    `futures sale ${formatRate(entry.futures_sale)} of traded value`,
  ].join("; ");
}

function describePair(entry: PerInstrumentEntry): string {
  return `futures ${formatRate(entry.futures)}; options ${formatRate(entry.options)} of premium`;
}

function describeRate(entry: SingleRateEntry): string {
  return formatRate(entry.rate);
}

export interface RegimeRow {
  readonly key: SeriesKey;
  readonly effective_from: string;
  readonly rates: string;
  readonly status: SttEntry["status"];
  readonly source: string;
}

/** Every entry of one series as display rows, oldest first. */
export function seriesRows(regimes: Regimes, key: SeriesKey): RegimeRow[] {
  const describe = (): string[] => {
    switch (key) {
      case "stt": return regimes.stt.map(describeStt);
      case "sebi_fee": return regimes.sebi_fee.map(describeRate);
      case "gst": return regimes.gst.map(describeRate);
      default: return regimes[key].map(describePair);
    }
  };
  const rates = describe();
  return regimes[key].map((entry, index) => ({
    key, effective_from: entry.effective_from, rates: rates[index] ?? "",
    status: entry.status, source: entry.source,
  }));
}
