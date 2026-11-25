import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, test } from "vitest";
import { parseTestA } from "../data/guards";
import { formatDate, formatRate, formatRupees, formatSigned } from "./format";
import { histogram, mean, median, monthlyMedians, niceStep, pooledInterestByRegime } from "./stats";

const testA = parseTestA(
  JSON.parse(readFileSync(resolve(process.cwd(), "public/data/test_a.json"), "utf8")) as unknown,
);

describe("descriptive statistics", () => {
  test("mean and median, including the even-length and empty cases", () => {
    expect(mean([1, 2, 6])).toBe(3);
    expect(median([5, 1, 3])).toBe(3);
    expect(median([4, 1, 3, 2])).toBe(2.5);
    expect(median([])).toBeNaN();
  });

  test("recomputed headline figures agree with the ones stored in the file", () => {
    const pre = testA.expiries.filter((row) => row.d < testA.event).map((row) => row.share);
    const post = testA.expiries.filter((row) => row.d >= testA.event).map((row) => row.share);

    expect(mean(pre)).toBeCloseTo(testA.headline.mean_share_pre, 3);
    expect(median(post)).toBeCloseTo(testA.headline.median_share_post, 3);
    expect(pre.every((share) => share > 0)).toBe(true);
  });

  test("pooled open interest retained: 11-16% before, 59% after, out-of-the-money flat", () => {
    const [first, second, third] = pooledInterestByRegime(testA.expiries);

    expect(first?.itm).toBeCloseTo(0.156, 3);
    expect(second?.itm).toBeCloseTo(0.113, 3);
    expect(third?.itm).toBeCloseTo(0.586, 3);
    expect(Math.abs((third?.otm ?? 0) - (second?.otm ?? 0))).toBeLessThan(0.05);
  });

  test("monthly medians never blend the two sides of the tax change", () => {
    const points = monthlyMedians(testA.expiries, testA.event);
    const total = points.reduce((sum, point) => sum + point.n, 0);
    const midMonth = monthlyMedians(testA.expiries, "2019-08-20")
      .filter((point) => point.d === "2019-08-15" && point.symbol === "BANKNIFTY");

    expect(total).toBe(testA.expiries.length);
    expect(points.filter((point) => point.d < "2019-09-01").every((point) => !point.after)).toBe(true);
    expect(points.filter((point) => point.d > "2019-09-01").every((point) => point.after)).toBe(true);
    expect(midMonth.map((point) => point.after)).toEqual([false, true]);
  });
});

describe("histogram", () => {
  test("every value lands in exactly one bin and edges are clean", () => {
    const values = testA.placebo.box_share.shifts.map((shift) => shift.v);
    const bins = histogram(values, 0.02);

    expect(bins.reduce((sum, bin) => sum + bin.count, 0)).toBe(values.length);
    expect(bins.every((bin) => Number.isInteger(Math.round(bin.x0 * 100)))).toBe(true);
    expect(bins[0]?.x0).toBeLessThanOrEqual(Math.min(...values));
  });

  test("niceStep picks 1, 2 or 5 times a power of ten", () => {
    expect(niceStep(0.2, 10)).toBeCloseTo(0.02, 12);
    expect(niceStep(1.23, 12)).toBeCloseTo(0.2, 12);
    expect(niceStep(0, 10)).toBe(1);
  });
});

describe("formatting", () => {
  test("rupees use Indian grouping and never round a real charge to zero", () => {
    expect(formatRupees(1625000)).toBe("₹16,25,000.00");
    expect(formatRupees(0.00000975)).toBe("₹0.00000975");
    expect(formatRupees(-29.13)).toBe("−₹29.13");
    expect(formatRupees(0)).toBe("₹0.00");
  });

  test("rates, signed shifts and dates", () => {
    expect(formatRate(0.0003553)).toBe("0.03553%");
    expect(formatRate(0.00125)).toBe("0.125%");
    expect(formatSigned(0.4948)).toBe("+0.49");
    expect(formatSigned(-1.6222)).toBe("−1.62");
    expect(formatSigned(0.001)).toBe("0.00");
    expect(formatDate("2019-09-01")).toBe("1 Sep 2019");
  });
});
