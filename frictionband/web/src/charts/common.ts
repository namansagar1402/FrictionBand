/** Axis, tooltip and reference-line pieces shared by every chart, so they all read as one system. */
import type { TooltipComponentFormatterCallbackParams } from "echarts";
import type { ChartOption } from "./echarts";
import type { ChartTokens } from "./tokens";

export function px(tokens: ChartTokens, size: number): number {
  return Math.round(size * tokens.scale);
}

export function axisLabel(tokens: ChartTokens) {
  return { color: tokens.ink3, fontFamily: tokens.mono, fontSize: px(tokens, 11) };
}

export function timeAxis(tokens: ChartTokens, min: string, max: string): NonNullable<ChartOption["xAxis"]> {
  return {
    type: "time", min, max,
    axisLine: { lineStyle: { color: tokens.ruleStrong } },
    axisTick: { lineStyle: { color: tokens.ruleStrong } },
    axisLabel: { ...axisLabel(tokens), hideOverlap: true },
    splitLine: { show: false },
  };
}

interface ValueAxisOptions {
  readonly min?: number;
  readonly max?: number;
  readonly interval?: number;
  readonly formatter?: (value: number) => string;
}

export function valueAxis(tokens: ChartTokens, options: ValueAxisOptions = {}): NonNullable<ChartOption["yAxis"]> {
  return {
    type: "value", min: options.min, max: options.max, interval: options.interval,
    axisLine: { show: false }, axisTick: { show: false },
    axisLabel: { ...axisLabel(tokens), formatter: options.formatter, showMinLabel: true, showMaxLabel: true },
    splitLine: { lineStyle: { color: tokens.rule, width: 1 } },
  };
}

export type TooltipRow = readonly [label: string, value: string];

/** Built with DOM nodes and textContent, so nothing from a data file is ever parsed as HTML. */
export function tooltipNode(title: string, rows: readonly TooltipRow[]): HTMLElement {
  const root = document.createElement("div");
  root.className = "chart-tip";
  const heading = document.createElement("div");
  heading.className = "chart-tip-title";
  heading.textContent = title;
  root.append(heading);
  for (const [label, value] of rows) {
    const row = document.createElement("div");
    row.className = "chart-tip-row";
    const key = document.createElement("span");
    key.textContent = label;
    const number = document.createElement("span");
    number.className = "num";
    number.textContent = value;
    row.append(key, number);
    root.append(row);
  }
  return root;
}

export type TipLookup = (seriesIndex: number, dataIndex: number) => HTMLElement | null;

/** Item tooltip whose content comes from a lookup into the chart's own source rows. */
export function itemTooltip(tokens: ChartTokens, lookup: TipLookup): NonNullable<ChartOption["tooltip"]> {
  return {
    trigger: "item", confine: true, padding: 0, borderWidth: 1,
    backgroundColor: tokens.raised, borderColor: tokens.ruleStrong,
    textStyle: { color: tokens.ink, fontFamily: tokens.sans, fontSize: px(tokens, 12) },
    extraCssText: "box-shadow: 0 6px 20px rgb(0 0 0 / 0.14); border-radius: 4px;",
    formatter: (params: TooltipComponentFormatterCallbackParams) => {
      const item = Array.isArray(params) ? params[0] : params;
      if (!item || item.seriesIndex === undefined) return "";
      return lookup(item.seriesIndex, item.dataIndex) ?? "";
    },
  };
}

interface RuleOptions {
  readonly strong?: boolean;
  readonly align?: "left" | "center" | "right";
}

/** A labelled vertical rule at a date: the visual anchor for "the rule changed here". */
export function dateRule(tokens: ChartTokens, date: string, label: string, options: RuleOptions = {}) {
  const strong = options.strong ?? true;
  return {
    xAxis: date,
    lineStyle: { color: strong ? tokens.ink : tokens.ink3, width: strong ? 1.25 : 1, type: strong ? "solid" as const : "dashed" as const },
    label: {
      formatter: label, position: "end" as const, align: options.align ?? "center",
      color: strong ? tokens.ink : tokens.ink2, fontFamily: tokens.sans,
      fontSize: px(tokens, 11), fontWeight: strong ? 600 : 400, lineHeight: px(tokens, 14),
    },
  };
}

/** A labelled horizontal segment between two dates, used for a period's mean or median. */
export function levelSegment(tokens: ChartTokens, from: string, to: string, level: number, label: string, color: string) {
  const start = {
    coord: [from, level],
    lineStyle: { color, width: 2, type: "solid" as const },
    label: {
      formatter: label, position: "insideEndTop" as const, color: tokens.ink,
      fontFamily: tokens.mono, fontSize: px(tokens, 11), fontWeight: 600,
      backgroundColor: tokens.surface, padding: [2, 4], borderRadius: 2,
    },
  };
  const end = { coord: [to, level] };
  return [start, end] as [typeof start, typeof end];
}
