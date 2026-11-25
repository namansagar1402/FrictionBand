import type { BoxShareMode } from "../../charts/BoxShareChart";
import type { LegendItem } from "../../components/Figure";

const SIDES: readonly LegendItem[] = [
  { label: "Before 1 Sep 2019: exercise taxed on contract value", shape: "dot", tone: "ochre" },
  { label: "After: exercise taxed on intrinsic value", shape: "dot", tone: "indigo" },
];

export function boxShareLegend(mode: BoxShareMode): readonly LegendItem[] {
  return mode === "weekly"
    ? [...SIDES,
      { label: "Bank Nifty (filled circle)", shape: "dot", tone: "neutral" },
      { label: "Nifty (hollow diamond)", shape: "diamond", tone: "neutral" }]
    : [...SIDES,
      { label: "Bank Nifty (solid line)", shape: "line", tone: "neutral" },
      { label: "Nifty (dashed line)", shape: "dash", tone: "neutral" }];
}

export const PLACEBO_LEGEND: readonly LegendItem[] = [
  { label: "Placebo break dates", shape: "bar", tone: "neutral" },
  { label: "The real date, 1 Sep 2019", shape: "rule", tone: "ink" },
];

export const OI_LEGEND: readonly LegendItem[] = [
  { label: "Taxed on contract value", shape: "bar", tone: "ochre" },
  { label: "Taxed on intrinsic value", shape: "bar", tone: "indigo" },
  { label: "Bank Nifty (filled)", shape: "bar", tone: "neutral" },
  { label: "Nifty (outline)", shape: "bar-hollow", tone: "neutral" },
];

export function gapLegend(sameUpper: boolean): readonly LegendItem[] {
  const which = sameUpper ? "Lower bound" : "Bounds";
  return [
    { label: "Daily gap, median across strikes", shape: "dot", tone: "neutral" },
    { label: `${which} if a long future held to expiry is not taxed (solid)`, shape: "line", tone: "indigo" },
    { label: `${which} if it is taxed (dashed)`, shape: "dash", tone: "ochre" },
    ...(sameUpper ? [{ label: "Upper bound, the same under both readings", shape: "line", tone: "neutral" } as const] : []),
    { label: "20th to 80th percentile of each period", shape: "band", tone: "neutral" },
  ];
}
