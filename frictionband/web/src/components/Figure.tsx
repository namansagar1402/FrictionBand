import type { ReactNode } from "react";

export type SwatchShape = "dot" | "diamond" | "line" | "dash" | "bar" | "bar-hollow" | "band" | "rule";
export type SwatchTone = "ochre" | "indigo" | "neutral" | "ink";

export interface LegendItem {
  readonly label: string;
  readonly shape: SwatchShape;
  readonly tone: SwatchTone;
}

/** HTML legend: every series is named in text, with its colour and its second cue (shape or dash). */
export function Legend({ items }: { readonly items: readonly LegendItem[] }) {
  return (
    <ul className="legend" aria-label="Legend">
      {items.map((item) => (
        <li key={item.label}>
          <span className={`swatch swatch-${item.shape} tone-${item.tone}`} aria-hidden="true" />
          {item.label}
        </li>
      ))}
    </ul>
  );
}

type FigureProps = {
  title: string;
  subtitle?: ReactNode;
  legend?: readonly LegendItem[];
  controls?: ReactNode;
  /** The same data as the chart, as a <table>. Shown inside a "View as table" disclosure. */
  table: ReactNode;
  note?: ReactNode;
  children: ReactNode;
};

/** A chart with its title, legend, optional controls and its table alternative. */
export function Figure({ title, subtitle, legend, controls, table, note, children }: FigureProps) {
  return (
    <figure className="figure">
      <figcaption className="figure-head">
        <div>
          <h3 className="figure-title">{title}</h3>
          {subtitle && <p className="figure-sub">{subtitle}</p>}
        </div>
        {controls}
      </figcaption>
      {legend && <Legend items={legend} />}
      {children}
      {note && <p className="figure-note">{note}</p>}
      <details className="table-view">
        <summary>View as table</summary>
        {table}
      </details>
    </figure>
  );
}
