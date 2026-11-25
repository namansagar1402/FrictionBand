import { useMemo } from "react";
import type { ExpiryRow, IndexSymbol, TestA } from "../data/types";
import { addDays } from "../lib/dates";
import { formatDate, formatMonth, formatNumber, symbolName } from "../lib/format";
import { monthlyMedians, type MonthlyPoint } from "../lib/stats";
import { dateRule, itemTooltip, levelSegment, px, timeAxis, tooltipNode, valueAxis } from "./common";
import { EChart } from "./EChart";
import type { ChartOption, LineSeriesOption, ScatterSeriesOption } from "./echarts";
import { useChartTokens, type ChartTokens } from "./tokens";

export type BoxShareMode = "weekly" | "monthly";

type Props = { testA: TestA; mode: BoxShareMode; compact?: boolean };

/** Colour says which side of the tax change; marker shape and fill say which index. */
const GROUPS: readonly { symbol: IndexSymbol; after: boolean }[] = [
  { symbol: "BANKNIFTY", after: false }, { symbol: "BANKNIFTY", after: true },
  { symbol: "NIFTY", after: false }, { symbol: "NIFTY", after: true },
];

function markStyle(tokens: ChartTokens, symbol: IndexSymbol, after: boolean) {
  const color = after ? tokens.indigo : tokens.ochre;
  const hollow = symbol === "NIFTY";
  return {
    symbol: hollow ? "diamond" : "circle",
    itemStyle: { color: hollow ? tokens.raised : color, borderColor: color, borderWidth: hollow ? 1.25 : 0, opacity: 0.85 },
    color,
  };
}

function weeklyTip(row: ExpiryRow): HTMLElement {
  return tooltipNode(`${symbolName(row.s)} · ${formatDate(row.d)}`, [
    ["Share of two tax charges", formatNumber(row.share)],
    ["Box discount (points)", formatNumber(row.box)],
    ["Two tax charges (points)", formatNumber(row.two_taxes)],
    ["Index level", formatNumber(row.spot)],
  ]);
}

function monthlyTip(point: MonthlyPoint): HTMLElement {
  return tooltipNode(`${symbolName(point.symbol)} · ${formatMonth(point.d)}`, [
    ["Median share", formatNumber(point.median)],
    ["Expiries in month", String(point.n)],
  ]);
}

function referenceLines(testA: TestA, tokens: ChartTokens, compact: boolean) {
  const first = testA.expiries[0]?.d ?? testA.event;
  const last = testA.expiries.at(-1)?.d ?? testA.event;
  const { headline } = testA;
  // On a phone the label wraps so it cannot run into the opt-out label beside it.
  const eventNote = tokens.narrow ? "exercise tax moves\nto intrinsic value" : "exercise tax moves to intrinsic value";
  const rules = [
    dateRule(tokens, testA.event, `${formatDate(testA.event)}\n${eventNote}`),
    ...(compact ? [] : [dateRule(tokens, testA.opt_out_start, `${formatDate(testA.opt_out_start)}\nopt-out available`, { strong: false })]),
    { yAxis: 0, lineStyle: { color: tokens.ink3, width: 1, type: "solid" as const }, label: { show: false } },
  ];
  return {
    silent: true, symbol: "none", animation: false,
    data: [
      ...rules,
      levelSegment(tokens, first, addDays(testA.event, -1), headline.mean_share_pre, `before: mean ${formatNumber(headline.mean_share_pre)}`, tokens.ochre),
      levelSegment(tokens, testA.event, last, headline.median_share_post, `after: median ${formatNumber(headline.median_share_post)}`, tokens.indigo),
    ],
  };
}

function buildOption(testA: TestA, mode: BoxShareMode, compact: boolean, tokens: ChartTokens): ChartOption {
  const monthly = monthlyMedians(testA.expiries, testA.event);
  const weeklyRows = GROUPS.map((group) =>
    testA.expiries.filter((row) => row.s === group.symbol && row.d >= testA.event === group.after));
  const monthlyRows = GROUPS.map((group) =>
    monthly.filter((point) => point.symbol === group.symbol && point.after === group.after));
  const marks = referenceLines(testA, tokens, compact);

  const series = GROUPS.map((group, index): ScatterSeriesOption | LineSeriesOption => {
    const style = markStyle(tokens, group.symbol, group.after);
    const name = `${symbolName(group.symbol)}, ${group.after ? "after" : "before"}`;
    const markLine = index === 0 ? marks : undefined;
    const size = px(tokens, group.symbol === "NIFTY" ? 6.5 : 5) - (compact ? 1 : 0);
    if (mode === "weekly") {
      return {
        type: "scatter", name, symbol: style.symbol, symbolSize: size, itemStyle: style.itemStyle, markLine,
        data: (weeklyRows[index] ?? []).map((row) => [row.d, row.share]),
      };
    }
    return {
      type: "line", name, symbol: style.symbol, symbolSize: size + 1, itemStyle: style.itemStyle, markLine,
      lineStyle: { color: style.color, width: 1.5, type: group.symbol === "NIFTY" ? "dashed" : "solid" },
      data: (monthlyRows[index] ?? []).map((point) => [point.d, point.median]),
    };
  });

  const first = testA.expiries[0]?.d ?? testA.event;
  const last = testA.expiries.at(-1)?.d ?? testA.event;
  return {
    grid: { top: px(tokens, tokens.narrow ? 66 : 50), right: px(tokens, 16), bottom: px(tokens, 32), left: px(tokens, 40) },
    xAxis: timeAxis(tokens, addDays(first, -25), addDays(last, 25)),
    yAxis: valueAxis(tokens, { min: -0.25, max: 1.5, interval: 0.25, formatter: (value) => (Number.isInteger(value * 2) ? value.toFixed(1) : "") }),
    tooltip: itemTooltip(tokens, (seriesIndex, dataIndex) => {
      const weekly = weeklyRows[seriesIndex]?.[dataIndex];
      const month = monthlyRows[seriesIndex]?.[dataIndex];
      if (mode === "weekly") return weekly ? weeklyTip(weekly) : null;
      return month ? monthlyTip(month) : null;
    }),
    series,
  };
}

/** Box discount as a share of two tax charges, one mark per expiry (or per month), across the 2019 change. */
export function BoxShareChart({ testA, mode, compact = false }: Props) {
  const tokens = useChartTokens();
  const option = useMemo(() => buildOption(testA, mode, compact, tokens), [testA, mode, compact, tokens]);
  const { headline } = testA;
  const label =
    `Box discount as a share of two tax charges for ${headline.n_pre + headline.n_post} index expiries. ` +
    `It averages ${formatNumber(headline.mean_share_pre)} before ${formatDate(testA.event)} ` +
    `and has a median of ${formatNumber(headline.median_share_post)} after.`;
  return <EChart option={option} height={px(tokens, compact ? 340 : 440)} ariaLabel={label} />;
}
