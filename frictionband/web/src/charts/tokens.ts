import { useMemo } from "react";
import { useSettings } from "../app/SettingsContext";

/** Chart colours and type, read from the CSS custom properties so CSS stays the single source. */
export interface ChartTokens {
  readonly ink: string;
  readonly ink2: string;
  readonly ink3: string;
  readonly rule: string;
  readonly ruleStrong: string;
  readonly surface: string;
  readonly raised: string;
  /** Taxed / before-change side. */
  readonly ochre: string;
  /** Untaxed / after-change side. */
  readonly indigo: string;
  /** Marks that belong to neither side. */
  readonly neutral: string;
  readonly band: string;
  readonly sans: string;
  readonly mono: string;
  /** 1, or 1.25 in presentation mode. Multiply every pixel size in a chart by it. */
  readonly scale: number;
}

const PRESENT_SCALE = 1.25;

function readTokens(scale: number): ChartTokens {
  const style = getComputedStyle(document.documentElement);
  const read = (name: string): string => style.getPropertyValue(name).trim();
  return {
    ink: read("--ink"), ink2: read("--ink-2"), ink3: read("--ink-3"),
    rule: read("--rule"), ruleStrong: read("--rule-strong"),
    surface: read("--surface"), raised: read("--surface-raised"),
    ochre: read("--ochre"), indigo: read("--indigo"),
    neutral: read("--neutral-mark"), band: read("--band"),
    sans: read("--font-sans"), mono: read("--font-mono"),
    scale,
  };
}

export function useChartTokens(): ChartTokens {
  const { theme, present } = useSettings();
  // `theme` is not read inside, but the CSS variables change with it, so it must invalidate the memo.
  return useMemo(() => readTokens(present ? PRESENT_SCALE : 1), [theme, present]);
}
