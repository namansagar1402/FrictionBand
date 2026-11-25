import { useEffect, useRef } from "react";
import { prefersReducedMotion } from "../app/settings";
import { echarts, type ChartOption } from "./echarts";

type Props = {
  option: ChartOption;
  /** Height in CSS pixels, already scaled for presentation mode by the caller. */
  height: number;
  /** One sentence saying what the chart shows; the full data is in the table beside it. */
  ariaLabel: string;
};

/** Thin React wrapper: one ECharts instance per element, resized with its container. */
export function EChart({ option, height, ariaLabel }: Props) {
  const elementRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<ReturnType<typeof echarts.init> | null>(null);

  useEffect(() => {
    const element = elementRef.current;
    if (!element) return undefined;
    const chart = echarts.init(element, null, { renderer: "svg" });
    chartRef.current = chart;
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(element);
    return () => {
      observer.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    chartRef.current?.setOption(
      { ...option, animation: !prefersReducedMotion(), animationDuration: 350 },
      { notMerge: true },
    );
  }, [option]);

  // Height changes (presentation mode) do not fire ResizeObserver before paint, so resize explicitly.
  useEffect(() => {
    chartRef.current?.resize();
  }, [height]);

  return <div ref={elementRef} className="chart" style={{ height }} role="img" aria-label={ariaLabel} />;
}
