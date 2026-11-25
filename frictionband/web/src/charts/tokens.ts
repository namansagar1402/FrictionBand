import { useMemo, useSyncExternalStore } from "react";
import { useSettings } from "../app/SettingsContext";

/** Chart colours and type, read from the CSS custom properties so CSS stays the single source. */
export interface ChartTokens {
  readonly ink: string;
  readonly ink2: string;
  readonly ink3: string;
  readonly ruleStrong: string;
  /** Gridlines: quieter than any rule on the page. */
  readonly grid: string;
  /** The card a chart sits on: fill for hollow marks and label backgrounds. */
  readonly raised: string;
  /** Taxed / before-change side. */
  readonly ochre: string;
  /** Untaxed / after-change side. */
  readonly indigo: string;
  /** Marks that belong to neither side. */
  readonly neutral: string;
  readonly band: string;
  readonly sans: string;
  /** 1, or 1.25 in presentation mode. Multiply every pixel size in a chart by it. */
  readonly scale: number;
  /** True on phone-width viewports, where charts wrap or shorten their in-plot labels. */
  readonly narrow: boolean;
}

const PRESENT_SCALE = 1.25;

const NARROW_QUERY = "(max-width: 40em)";

function subscribeNarrow(onChange: () => void): () => void {
  const query = window.matchMedia(NARROW_QUERY);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}

function isNarrow(): boolean {
  return window.matchMedia(NARROW_QUERY).matches;
}

function readTokens(scale: number, narrow: boolean): ChartTokens {
  const style = getComputedStyle(document.documentElement);
  const read = (name: string): string => style.getPropertyValue(name).trim();
  return {
    ink: read("--ink"), ink2: read("--ink-2"), ink3: read("--ink-3"),
    ruleStrong: read("--rule-strong"), grid: read("--grid"),
    raised: read("--surface-raised"),
    ochre: read("--ochre"), indigo: read("--indigo"),
    neutral: read("--neutral-mark"), band: read("--band"),
    sans: read("--font-sans"),
    scale, narrow,
  };
}

export function useChartTokens(): ChartTokens {
  const { theme, present } = useSettings();
  // `theme` is not read inside, but the CSS variables change with it, so it must invalidate the memo.
  const narrow = useSyncExternalStore(subscribeNarrow, isNarrow);
  return useMemo(() => readTokens(present ? PRESENT_SCALE : 1, narrow), [theme, present, narrow]);
}
