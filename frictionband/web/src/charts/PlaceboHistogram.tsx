import type { CustomSeriesRenderItem } from "echarts";
import { useMemo } from "react";
import type { PlaceboOutcome } from "../data/types";
import { formatDate, formatSigned } from "../lib/format";
import { histogram, niceStep, type Bin } from "../lib/stats";
import { axisLabel, itemTooltip, px, tooltipNode, valueAxis } from "./common";
import { EChart } from "./EChart";
import type { ChartOption } from "./echarts";
import { useChartTokens, type ChartTokens } from "./tokens";

type Props = { outcome: PlaceboOutcome; outcomeName: string };

const TARGET_BINS = 12;
const BAR_GAP = 1;

export function placeboBins(outcome: PlaceboOutcome): Bin[] {
  const values = outcome.shifts.map((shift) => shift.v);
  const span = Math.max(...values) - Math.min(...values);
  return histogram(values, niceStep(span, TARGET_BINS));
}

/** Histogram bars drawn edge to edge on a value axis, so the real shift can sit on the same scale. */
function barRenderer(fill: string): CustomSeriesRenderItem {
  return (_params, api) => {
    const topLeft = api.coord([Number(api.value(0)), Number(api.value(2))]);
    const bottomRight = api.coord([Number(api.value(1)), 0]);
    const [left = 0, top = 0] = topLeft;
    const [right = 0, bottom = 0] = bottomRight;
    return {
      type: "rect",
      shape: { x: left + BAR_GAP, y: top, width: Math.max(right - left - 2 * BAR_GAP, 1), height: bottom - top },
      style: { fill },
    };
  };
}

function buildOption(outcome: PlaceboOutcome, bins: readonly Bin[], tokens: ChartTokens): ChartOption {
  const step = (bins[0]?.x1 ?? 1) - (bins[0]?.x0 ?? 0);
  const lowest = Math.min(bins[0]?.x0 ?? 0, outcome.actual);
  const highest = Math.max(bins.at(-1)?.x1 ?? 0, outcome.actual);
  const tallest = Math.max(...bins.map((bin) => bin.count));
  // The real shift sits far outside the placebos; align its label so it never leaves the plot.
  const actualOnRight = outcome.actual > 0;
  return {
    grid: { top: px(tokens, 40), right: px(tokens, 18), bottom: px(tokens, 30), left: px(tokens, 34) },
    xAxis: {
      type: "value", min: lowest - 2 * step, max: highest + 2 * step,
      axisLine: { lineStyle: { color: tokens.ruleStrong } }, axisTick: { lineStyle: { color: tokens.ruleStrong } },
      axisLabel: { ...axisLabel(tokens), hideOverlap: true, formatter: (value: number) => formatSigned(value, 1) },
      splitLine: { show: false },
    },
    yAxis: valueAxis(tokens, { min: 0, max: Math.ceil((tallest * 1.15) / 10) * 10 }),
    tooltip: itemTooltip(tokens, (seriesIndex, dataIndex) => {
      const bin = bins[dataIndex];
      if (seriesIndex !== 0 || !bin) return null;
      return tooltipNode(`Shift from ${formatSigned(bin.x0)} to ${formatSigned(bin.x1)}`, [["Placebo dates", String(bin.count)]]);
    }),
    series: [{
      type: "custom", name: "Placebo dates", renderItem: barRenderer(tokens.neutral),
      encode: { x: [0, 1], y: 2 },
      data: bins.map((bin) => [bin.x0, bin.x1, bin.count]),
      markLine: {
        silent: true, animation: false, symbol: ["none", "diamond"], symbolSize: px(tokens, 9),
        data: [{
          xAxis: outcome.actual,
          lineStyle: { color: tokens.ink, width: 1.5, type: "solid" },
          label: {
            formatter: `real date ${formatSigned(outcome.actual)}`, position: "end",
            align: actualOnRight ? "right" : "left", padding: actualOnRight ? [0, 8, 0, 0] : [0, 0, 0, 8],
            color: tokens.ink, fontFamily: tokens.sans, fontSize: px(tokens, 12), fontWeight: 600,
          },
        }],
      },
    }],
  };
}

/** Where the real break date falls among the placebo break dates. */
export function PlaceboHistogram({ outcome, outcomeName }: Props) {
  const tokens = useChartTokens();
  const bins = useMemo(() => placeboBins(outcome), [outcome]);
  const option = useMemo(() => buildOption(outcome, bins, tokens), [outcome, bins, tokens]);
  const label =
    `Histogram of the shift in ${outcomeName} at ${outcome.n_placebos} placebo break dates. ` +
    `The largest is ${formatSigned(outcome.largest_placebo)} on ${formatDate(outcome.largest_placebo_date)}; ` +
    `the real date gives ${formatSigned(outcome.actual)}.`;
  return <EChart option={option} height={px(tokens, 250)} ariaLabel={label} />;
}
