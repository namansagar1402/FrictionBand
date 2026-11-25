import type { ReactNode } from "react";

type PageHeaderProps = {
  eyebrow: string;
  title: ReactNode;
  lede: ReactNode;
  /** The right-hand panel: something worth reading beside the title, never decoration. */
  aside: ReactNode;
  /** The title is a full sentence (the overview's thesis), set lighter and a step smaller. */
  statement?: boolean;
};

/** The band that opens every page: eyebrow, serif title and lede on the left, a panel on the right. */
export function PageHeader({ eyebrow, title, lede, aside, statement = false }: PageHeaderProps) {
  return (
    <header className={statement ? "page-band is-statement" : "page-band"}>
      <div className="container page-band-grid">
        <div className="page-band-main">
          <p className="eyebrow">{eyebrow}</p>
          <h1>{title}</h1>
          <p className="lede">{lede}</p>
        </div>
        <div className="page-band-aside">{aside}</div>
      </div>
    </header>
  );
}

type PanelProps = {
  id: string;
  title: string;
  note?: ReactNode;
  /** 2 beside a page title; 3 when the panel sits inside a section that has its own h2. */
  level?: 2 | 3;
  children: ReactNode;
};

/** A titled card. Used for the header panels and for small fact boxes beside prose. */
export function Panel({ id, title, note, level = 2, children }: PanelProps) {
  const Heading = level === 2 ? "h2" : "h3";
  return (
    <section className="panel card" aria-labelledby={id}>
      <div className="panel-head">
        <Heading id={id} className="panel-title">{title}</Heading>
        {note && <p className="panel-note">{note}</p>}
      </div>
      {children}
    </section>
  );
}

export interface Fact {
  readonly label: string;
  readonly value: ReactNode;
}

/** Label and value rows inside a panel. */
export function FactList({ facts }: { readonly facts: readonly Fact[] }) {
  return (
    <dl className="fact-list">
      {facts.map((fact) => (
        <div key={fact.label}>
          <dt>{fact.label}</dt>
          <dd>{fact.value}</dd>
        </div>
      ))}
    </dl>
  );
}
