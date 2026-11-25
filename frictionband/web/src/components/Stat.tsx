import type { ReactNode } from "react";

export type StatTone = "ochre" | "indigo" | "neutral";

type StatCardProps = {
  /** Small label above the figure. For a before/after figure it must name the side in words. */
  label: ReactNode;
  value: ReactNode;
  /** One line of detail beneath the figure. */
  detail?: ReactNode;
  /** Top accent: ochre for the taxed / before side, indigo for the after side, neutral otherwise. */
  tone?: StatTone;
  /** The figure a group builds up to, for example a total. */
  emphasis?: boolean;
};

/** One headline figure: label, value, detail. Every figure on the site uses this one card. */
export function StatCard({ label, value, detail, tone = "neutral", emphasis = false }: StatCardProps) {
  return (
    <div className={`stat-card tone-${tone}${emphasis ? " is-emphasis" : ""}`}>
      <dt className="stat-label">{label}</dt>
      <dd className="stat-value num">{value}</dd>
      {detail && <dd className="stat-detail">{detail}</dd>}
    </div>
  );
}

type StatGridProps = { children: ReactNode; compact?: boolean };

/** An even row of stat cards: four across, then two, then one. */
export function StatGrid({ children, compact = false }: StatGridProps) {
  return <dl className={compact ? "stat-grid is-compact" : "stat-grid"}>{children}</dl>;
}
