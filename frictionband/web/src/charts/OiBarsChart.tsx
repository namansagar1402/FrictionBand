import { useMemo } from "react";
import type { GroupRow, IndexSymbol, RegimeId } from "../data/types";
import { formatPercent, symbolName } from "../lib/format";
import { axisLabel, itemTooltip, LABEL_SIZE, px, tooltipNode, valueAxis } from "./common";
import { EChart } from "./EChart";
import type { BarSeriesOption, ChartOption } from "./echarts";
import { useChartTokens, type ChartTokens } from "./tokens";

export type Moneyness = "itm" | "otm";

type Props = { groups: readonly GroupRow[]; moneyness: Moneyness; yMax: number };

const REGIMES: readonly RegimeId[] = [1, 2, 3];
const SYMBOLS: readonly IndexSymbol[] = ["BANKNIFTY", "NIFTY"];
const AXIS_LABELS: Readonly<Record<RegimeId, string>> = {
  1: "contract value,\nno opt-out",
  2: "contract value,\nopt-out",
  3: "intrinsic\nvalue",
};

export function retained(group: GroupRow, moneyness: Moneyness): number | null {
  return moneyness === "itm" ? group.oi_itm_mean : group.oi_otm_mean;
}

function cell(groups: readonly GroupRow[], regime: RegimeId, symbol: IndexSymbol): GroupRow | undefined {
  return groups.find((group) => group.regime === regime && group.symbol === symbol);
}

function buildOption(groups: readonly GroupRow[], moneyness: Moneyness, yMax: number, tokens: ChartTokens): ChartOption {
  const series = SYMBOLS.map((symbol): BarSeriesOption => {
    const hollow = symbol === "NIFTY";
    return {
      type: "bar", name: symbolName(symbol), barWidth: px(tokens, 22), barGap: "70%",
      label: {
        show: true, position: "top", color: tokens.ink, fontFamily: tokens.sans, fontSize: px(tokens, LABEL_SIZE), fontWeight: 500,
        formatter: (item) => (typeof item.value === "number" ? formatPercent(item.value) : ""),
      },
      data: REGIMES.map((regime) => {
        const color = regime === 3 ? tokens.indigo : tokens.ochre;
        const group = cell(groups, regime, symbol);
        const value = group ? retained(group, moneyness) : null;
        return {
          // "-" is ECharts' marker for a missing value: no bar is drawn.
          value: value ?? "-",
          itemStyle: {
            color: hollow ? tokens.raised : color, borderColor: color, borderWidth: hollow ? 1.5 : 0,
            borderRadius: [3, 3, 0, 0],
          },
        };
      }),
    };
  });
  return {
    grid: { top: px(tokens, 24), right: px(tokens, 8), bottom: px(tokens, 50), left: px(tokens, 52) },
    xAxis: {
      type: "category", data: REGIMES.map((regime) => AXIS_LABELS[regime]),
      axisLine: { lineStyle: { color: tokens.ruleStrong } }, axisTick: { show: false },
      axisLabel: { ...axisLabel(tokens), interval: 0, lineHeight: px(tokens, 16) },
    },
    yAxis: valueAxis(tokens, { min: 0, max: yMax, interval: 0.5, formatter: (value) => formatPercent(value) }),
    tooltip: itemTooltip(tokens, (seriesIndex, dataIndex) => {
      const symbol = SYMBOLS[seriesIndex];
      const regime = REGIMES[dataIndex];
      const group = symbol && regime ? cell(groups, regime, symbol) : undefined;
      const value = group ? retained(group, moneyness) : null;
      if (!group || value === null) return null;
      return tooltipNode(`${symbolName(group.symbol)} · ${group.regime_label}`, [
        ["Open interest retained", formatPercent(value, 1)],
        ["Expiries", String(group.n)],
      ]);
    }),
    series,
  };
}

/** Open interest left at the expiry close as a share of the previous day's, by regime and index. */
export function OiBarsChart({ groups, moneyness, yMax }: Props) {
  const tokens = useChartTokens();
  const option = useMemo(() => buildOption(groups, moneyness, yMax, tokens), [groups, moneyness, yMax, tokens]);
  const side = moneyness === "itm" ? "in-the-money" : "out-of-the-money";
  const label = `Bar chart of open interest retained at the expiry close in ${side} strikes, for three tax regimes and two indices.`;
  return <EChart option={option} height={px(tokens, 270)} ariaLabel={label} />;
}
