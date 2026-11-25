import { useMemo } from "react";
import type { BoundsByPeriod, GapDay, Period, TestB } from "../data/types";
import { addDays } from "../lib/dates";
import { formatDate, formatSigned } from "../lib/format";
import { dateRule, itemTooltip, LABEL_SIZE, px, timeAxis, tooltipNode, valueAxis } from "./common";
import { EChart } from "./EChart";
import type { ChartOption, LineSeriesOption } from "./echarts";
import { useChartTokens, type ChartTokens } from "./tokens";

type Props = { testB: TestB; eventLabel: string };

interface Span {
  readonly first: string;
  readonly last: string;
}

function span(days: readonly GapDay[], period: Period): Span {
  const inPeriod = days.filter((day) => day.period === period);
  return { first: inPeriod[0]?.d ?? "", last: inPeriod.at(-1)?.d ?? "" };
}

function gapSeries(days: readonly GapDay[], tokens: ChartTokens, name: string): LineSeriesOption {
  return {
    type: "line", name, symbol: "circle", symbolSize: px(tokens, 5.5),
    lineStyle: { color: tokens.ink3, width: 1 },
    itemStyle: { color: tokens.neutral, borderColor: tokens.raised, borderWidth: 1 },
    data: days.map((day) => [day.d, day.gap]),
  };
}

/** One statutory bound as a step at the tax date, labelled at both ends. */
function boundSeries(
  testB: TestB, tokens: ChartTokens, bounds: BoundsByPeriod, edge: 0 | 1,
  style: { name: string; color: string; dashed: boolean; endLabel: string | null; labelAbove: boolean },
): LineSeriesOption {
  const first = testB.days[0]?.d ?? testB.event;
  const last = testB.days.at(-1)?.d ?? testB.event;
  const pre = bounds.pre[edge];
  const post = bounds.post[edge];
  // The legend names each bound, so on a phone the end label carries the value alone.
  const endText = tokens.narrow ? formatSigned(post, 1) : `${style.endLabel} ${formatSigned(post, 1)}`;
  const label = (text: string, align: "left" | "right") => ({
    show: true, formatter: text, position: style.labelAbove ? "top" as const : "bottom" as const, align,
    color: tokens.ink, fontFamily: tokens.sans, fontSize: px(tokens, LABEL_SIZE), distance: px(tokens, 4),
    backgroundColor: tokens.raised, padding: [1, 3], borderRadius: 2,
  });
  return {
    // Labels attach to symbols, so the end points keep a symbol too small to see on a 2px line.
    type: "line", name: style.name, symbol: "circle", symbolSize: 1, z: 3, silent: true,
    itemStyle: { color: style.color },
    lineStyle: { color: style.color, width: 2, type: style.dashed ? [6, 4] : "solid" },
    data: [
      { value: [first, pre], label: style.endLabel === null ? undefined : label(formatSigned(pre, 1), "left") },
      [testB.event, pre], [testB.event, post],
      { value: [last, post], label: style.endLabel === null ? undefined : label(endText, "right") },
    ],
  };
}

/** The two readings of the law differ only below zero in the shipped file; then the upper bound is drawn once. */
export function sameUpperBound(testB: TestB): boolean {
  const untaxed = testB.bounds_long_side_untaxed;
  const taxed = testB.bounds_long_side_taxed;
  return untaxed.pre[1] === taxed.pre[1] && untaxed.post[1] === taxed.post[1];
}

function buildOption(testB: TestB, eventLabel: string, tokens: ChartTokens): ChartOption {
  const pre = span(testB.days, "pre");
  const post = span(testB.days, "post");
  const { quantiles } = testB;
  const band = (range: Span, period: Period) => {
    const corner = { coord: [range.first, quantiles[period].p20], itemStyle: { color: tokens.band } };
    const opposite = { coord: [range.last, quantiles[period].p80] };
    return [corner, opposite] as [typeof corner, typeof opposite];
  };
  const days = [testB.days.filter((day) => day.period === "pre"), testB.days.filter((day) => day.period === "post")];
  const untaxed = testB.bounds_long_side_untaxed;
  const taxed = testB.bounds_long_side_taxed;
  const first = testB.days[0]?.d ?? testB.event;
  const last = testB.days.at(-1)?.d ?? testB.event;

  const beforeSeries: LineSeriesOption = {
    ...gapSeries(days[0] ?? [], tokens, "Daily gap, before"),
    markLine: {
      silent: true, symbol: "none", animation: false,
      data: [
        dateRule(tokens, testB.event, `${formatDate(testB.event)}\n${eventLabel}`),
        { yAxis: 0, lineStyle: { color: tokens.ink3, width: 1, type: "solid" }, label: { show: false } },
      ],
    },
    markArea: {
      silent: true, animation: false,
      data: [band(pre, "pre"), band(post, "post")],
    },
  };
  return {
    grid: { top: px(tokens, 50), right: px(tokens, 16), bottom: px(tokens, 32), left: px(tokens, 44) },
    xAxis: timeAxis(tokens, addDays(first, -4), addDays(last, 4)),
    yAxis: valueAxis(tokens, { min: -25, max: 20, interval: 5, formatter: (value) => formatSigned(value, 0) }),
    tooltip: itemTooltip(tokens, (seriesIndex, dataIndex) => {
      const day = days[seriesIndex]?.[dataIndex];
      if (!day) return null;
      return tooltipNode(formatDate(day.d), [
        ["Futures minus synthetic (points)", formatSigned(day.gap)],
        ["Spread across strikes (IQR)", day.iqr.toFixed(2)],
        ["Days to expiry", String(day.dte)],
      ]);
    }),
    series: [
      beforeSeries,
      gapSeries(days[1] ?? [], tokens, "Daily gap, after"),
      boundSeries(testB, tokens, untaxed, 0, { name: "Lower bound, long side untaxed", color: tokens.indigo, dashed: false, endLabel: "long side untaxed", labelAbove: true }),
      boundSeries(testB, tokens, taxed, 0, { name: "Lower bound, long side taxed", color: tokens.ochre, dashed: true, endLabel: "long side taxed", labelAbove: false }),
      ...(sameUpperBound(testB)
        ? [boundSeries(testB, tokens, untaxed, 1, { name: "Upper bound", color: tokens.ink3, dashed: false, endLabel: "upper bound, both readings", labelAbove: true })]
        : [
          boundSeries(testB, tokens, untaxed, 1, { name: "Upper bound, long side untaxed", color: tokens.indigo, dashed: false, endLabel: "untaxed", labelAbove: true }),
          boundSeries(testB, tokens, taxed, 1, { name: "Upper bound, long side taxed", color: tokens.ochre, dashed: true, endLabel: "taxed", labelAbove: false }),
        ]),
    ],
  };
}

/** Daily futures-minus-synthetic gap with both sets of statutory bounds stepping at the tax date. */
export function GapChart({ testB, eventLabel }: Props) {
  const tokens = useChartTokens();
  const option = useMemo(() => buildOption(testB, eventLabel, tokens), [testB, eventLabel, tokens]);
  const { pre, post } = testB.quantiles;
  const label =
    `Daily gap between the Nifty future and the option-implied forward, ${pre.n} days before and ${post.n} days after ` +
    `${formatDate(testB.event)}. The 20th percentile moves from ${formatSigned(pre.p20, 1)} to ${formatSigned(post.p20, 1)}; ` +
    `the 80th percentile stays near ${formatSigned(post.p80, 1)}.`;
  return <EChart option={option} height={px(tokens, 440)} ariaLabel={label} />;
}
