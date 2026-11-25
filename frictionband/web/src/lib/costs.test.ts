import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, test } from "vitest";
import { parseRegimes } from "../data/guards";
import {
  compareWithPreviousRegime, computeCosts, entryOn, exerciseOrSell, intrinsicValue,
  previousRegimeDate, regimeOn, type CostBreakdown, type CostInput, type LineKey,
} from "./costs";

const regimes = parseRegimes(
  JSON.parse(readFileSync(resolve(process.cwd(), "public/data/regimes.json"), "utf8")) as unknown,
);

function amount(result: CostBreakdown, key: LineKey): number {
  const line = result.lines.find((candidate) => candidate.key === key);
  if (!line) throw new Error(`no ${key} line`);
  return line.amount;
}

const sellOption: CostInput = {
  date: "2026-11-15", instrument: "option", side: "sell", price: 150, quantity: 65, brokerage: 20,
};
const sellFuture: CostInput = { ...sellOption, instrument: "future", price: 25000 };

describe("golden cases on 2026-11-15, brokerage 20", () => {
  test("selling an option at 150 x 65 matches the hand calculation", () => {
    const result = computeCosts(regimes, sellOption);

    expect(result.turnover).toBe(9750);
    expect(amount(result, "exchange")).toBeCloseTo(3.464175, 9);
    expect(amount(result, "sebi")).toBeCloseTo(0.00975, 9);
    expect(amount(result, "ipft")).toBeCloseTo(0.00000975, 12);
    expect(amount(result, "stt")).toBeCloseTo(14.625, 9);
    expect(amount(result, "stamp")).toBe(0);
    expect(result.totalExcludingStt).toBeCloseTo(27.6993, 3);
    expect(result.total).toBeCloseTo(27.6993 + 14.625, 3);
  });

  test("selling a future at 25,000 x 65 matches the hand calculation", () => {
    const result = computeCosts(regimes, sellFuture);

    expect(amount(result, "exchange")).toBeCloseTo(29.7375, 9);
    expect(amount(result, "sebi")).toBeCloseTo(1.625, 9);
    expect(amount(result, "ipft")).toBeCloseTo(0.001625, 9);
    expect(amount(result, "stt")).toBeCloseTo(812.5, 9);
    expect(result.totalExcludingStt).toBeCloseTo(60.6097, 3);
  });

  test("total is the sum of every line, brokerage included", () => {
    const result = computeCosts(regimes, sellFuture);
    const sum = result.lines.reduce((running, line) => running + line.amount, 0);

    expect(result.total).toBeCloseTo(sum, 9);
    expect(amount(result, "gst")).toBeCloseTo(0.18 * (20 + 29.7375 + 1.625 + 0.001625), 9);
  });
});

describe("side-specific rules", () => {
  test("buyers pay stamp duty and no STT", () => {
    const option = computeCosts(regimes, { ...sellOption, side: "buy" });
    const future = computeCosts(regimes, { ...sellFuture, side: "buy" });

    expect(amount(option, "stt")).toBe(0);
    expect(amount(option, "stamp")).toBeCloseTo(0.00003 * 9750, 9);
    expect(amount(future, "stt")).toBe(0);
    expect(amount(future, "stamp")).toBeCloseTo(0.00002 * 1625000, 9);
  });

  test("exercise carries no exchange charge, SEBI fee, levy or stamp duty", () => {
    const result = computeCosts(regimes, {
      date: "2019-08-29", instrument: "option", side: "exercise", price: 0, quantity: 20, brokerage: 20,
      exercise: { settlement: 27305, strike: 27300, optionType: "call" },
    });

    expect(amount(result, "exchange")).toBe(0);
    expect(amount(result, "sebi")).toBe(0);
    expect(amount(result, "ipft")).toBe(0);
    expect(amount(result, "stamp")).toBe(0);
    expect(amount(result, "gst")).toBeCloseTo(0.18 * 20, 9);
    expect(amount(result, "stt")).toBeCloseTo(0.00125 * 27305 * 20, 9);
  });

  test("an out-of-the-money option pays no exercise tax under either base", () => {
    const terms = { settlement: 27305, strike: 27400, optionType: "call" } as const;

    expect(exerciseOrSell(regimes, { date: "2019-08-29", ...terms }).taxIfExercised).toBe(0);
    expect(exerciseOrSell(regimes, { date: "2019-09-05", ...terms }).taxIfExercised).toBe(0);
    expect(intrinsicValue({ settlement: 27305, strike: 27400, optionType: "put" })).toBe(95);
  });
});

describe("the pre-2019 exercise trap", () => {
  const terms = { settlement: 27305, strike: 27300, optionType: "call" } as const;

  test("29 Aug 2019: tax of about 34.13 per unit swamps 5 points of intrinsic value", () => {
    const result = exerciseOrSell(regimes, { date: "2019-08-29", ...terms });

    expect(result.intrinsic).toBe(5);
    expect(result.base).toBe("settlement");
    expect(result.taxIfExercised).toBeCloseTo(34.13, 2);
    expect(result.taxExceedsIntrinsic).toBe(true);
    expect(result.netIfExercised).toBeCloseTo(5 - 34.13125, 6);
  });

  test("5 Sep 2019: the same contract pays about 0.006 per unit", () => {
    const result = exerciseOrSell(regimes, { date: "2019-09-05", ...terms });

    expect(result.base).toBe("intrinsic");
    expect(result.taxIfExercised).toBeCloseTo(0.00625, 6);
    expect(result.taxExceedsIntrinsic).toBe(false);
  });
});

describe("regime lookup", () => {
  test("the exercise base flips between 31 Aug and 1 Sep 2019", () => {
    expect(regimeOn(regimes, "2019-08-31").stt.option_exercise_base).toBe("settlement");
    expect(regimeOn(regimes, "2019-09-01").stt.option_exercise_base).toBe("intrinsic");
  });

  test("futures STT steps from 0.02% to 0.05% between 31 Mar and 1 Apr 2026", () => {
    expect(regimeOn(regimes, "2026-03-31").stt.futures_sale).toBe(0.0002);
    expect(regimeOn(regimes, "2026-04-01").stt.futures_sale).toBe(0.0005);
    expect(regimeOn(regimes, "2026-03-31").stt.effective_from).toBe("2024-10-01");
  });

  test("each series is looked up independently", () => {
    const snapshot = regimeOn(regimes, "2026-03-15");

    expect(snapshot.exchange_charge.effective_from).toBe("2026-03-01");
    expect(snapshot.stt.effective_from).toBe("2024-10-01");
  });

  test("a date before coverage is refused with a readable message", () => {
    expect(() => entryOn(regimes.stt, "2016-05-31")).toThrow(/before.*2016-06-01/);
    expect(() => regimeOn(regimes, "not-a-date")).toThrow(/YYYY-MM-DD/);
  });
});

describe("input validation", () => {
  test("rejects negative or non-finite numbers", () => {
    expect(() => computeCosts(regimes, { ...sellOption, price: -1 })).toThrow(/price/i);
    expect(() => computeCosts(regimes, { ...sellOption, quantity: Number.NaN })).toThrow(/quantity/i);
  });

  test("rejects exercising a future, and exercise without contract terms", () => {
    expect(() => computeCosts(regimes, { ...sellFuture, side: "exercise" })).toThrow(/future/i);
    expect(() => computeCosts(regimes, { ...sellOption, side: "exercise" })).toThrow(/strike/i);
  });
});

describe("compare with previous regime", () => {
  test("on 2026-11-15 the previous regime ends on 31 Mar 2026 and only STT changed", () => {
    expect(previousRegimeDate(regimes, "2026-11-15")).toBe("2026-03-31");
    const comparison = compareWithPreviousRegime(regimes, sellFuture);
    if (!comparison) throw new Error("expected a comparison");

    expect(comparison.changedSeries).toEqual(["stt"]);
    const changed = comparison.lines.filter((line) => line.changed).map((line) => line.key);
    expect(changed).toEqual(["stt"]);
    const stt = comparison.lines.find((line) => line.key === "stt");
    expect(stt?.before).toBeCloseTo(325, 9);
    expect(stt?.after).toBeCloseTo(812.5, 9);
  });

  test("there is nothing to compare before the first change in the file", () => {
    expect(previousRegimeDate(regimes, "2016-06-15")).toBeNull();
    expect(compareWithPreviousRegime(regimes, { ...sellOption, date: "2016-06-15" })).toBeNull();
  });
});
