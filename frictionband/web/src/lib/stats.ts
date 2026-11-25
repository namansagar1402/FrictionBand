/** Small descriptive statistics used to draw the charts. Nothing here changes a reported result. */
import type { ExpiryRow, IndexSymbol, RegimeId } from "../data/types";
import { monthKey } from "./dates";

export function mean(values: readonly number[]): number {
  if (values.length === 0) return Number.NaN;
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

export function median(values: readonly number[]): number {
  if (values.length === 0) return Number.NaN;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  const upper = sorted[middle] as number;
  return sorted.length % 2 === 1 ? upper : ((sorted[middle - 1] as number) + upper) / 2;
}

export interface MonthlyPoint {
  /** Mid-month date, YYYY-MM-15, for plotting on a time axis. */
  readonly d: string;
  readonly symbol: IndexSymbol;
  /** True when the expiries fall on or after the tax-change date. */
  readonly after: boolean;
  readonly median: number;
  readonly n: number;
}

/**
 * Median share per calendar month and index. The side of the tax change is part
 * of the key, so a month that straddled the change would give two points and
 * the two sides are never blended.
 */
export function monthlyMedians(rows: readonly ExpiryRow[], event: string): MonthlyPoint[] {
  const groups = new Map<string, ExpiryRow[]>();
  for (const row of rows) {
    const key = `${monthKey(row.d)}|${row.s}|${row.d >= event}`;
    groups.set(key, [...(groups.get(key) ?? []), row]);
  }
  return [...groups.values()]
    .map((group): MonthlyPoint => {
      const first = group[0] as ExpiryRow;
      return {
        d: `${monthKey(first.d)}-15`, symbol: first.s, after: first.d >= event,
        median: median(group.map((row) => row.share)), n: group.length,
      };
    })
    .sort((a, b) => a.d.localeCompare(b.d));
}

export interface Bin {
  readonly x0: number;
  readonly x1: number;
  readonly count: number;
}

/** A step of 1, 2 or 5 times a power of ten that gives roughly `target` bins. */
export function niceStep(span: number, target: number): number {
  if (!(span > 0) || !(target > 0)) return 1;
  const raw = span / target;
  const power = 10 ** Math.floor(Math.log10(raw));
  const scaled = raw / power;
  const nice = scaled <= 1 ? 1 : scaled <= 2 ? 2 : scaled <= 5 ? 5 : 10;
  return nice * power;
}

/** Equal-width bins aligned to multiples of `step`; every value lands in exactly one bin. */
export function histogram(values: readonly number[], step: number): Bin[] {
  if (values.length === 0 || !(step > 0)) return [];
  const first = Math.floor(Math.min(...values) / step);
  const last = Math.floor(Math.max(...values) / step);
  const counts = new Array<number>(last - first + 1).fill(0);
  for (const value of values) {
    const index = Math.floor(value / step) - first;
    counts[index] = (counts[index] ?? 0) + 1;
  }
  // Round the edges so 0.02 * 3 prints as 0.06, not 0.06000000000000001.
  const edge = (index: number): number => Number(((first + index) * step).toPrecision(12));
  return counts.map((count, index) => ({ x0: edge(index), x1: edge(index + 1), count }));
}

export interface PooledInterest {
  readonly regime: RegimeId;
  readonly n: number;
  readonly itm: number;
  readonly otm: number;
}

/** Mean open interest retained, pooled across both indices, for each regime. */
export function pooledInterestByRegime(rows: readonly ExpiryRow[]): PooledInterest[] {
  const regimes: readonly RegimeId[] = [1, 2, 3];
  return regimes.map((regime) => {
    const inRegime = rows.filter((row) => row.regime === regime);
    const present = (values: readonly (number | null)[]): number[] =>
      values.filter((value): value is number => value !== null);
    return {
      regime, n: inRegime.length,
      itm: mean(present(inRegime.map((row) => row.oi_itm))),
      otm: mean(present(inRegime.map((row) => row.oi_otm))),
    };
  });
}
