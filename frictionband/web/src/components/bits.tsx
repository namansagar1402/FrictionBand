import type { ReactNode } from "react";
import { prefersReducedMotion } from "../app/settings";
import type { SourceStatus } from "../data/types";

const STATUS_GLYPH: Readonly<Record<SourceStatus, string>> = { verified: "●", secondary: "◐", unverified: "○" };
const STATUS_TITLE: Readonly<Record<SourceStatus, string>> = {
  verified: "Read in a primary document this project could open",
  secondary: "Taken from a broker bulletin or another secondary source",
  unverified: "Recalled or inferred; confirm against the circular before relying on it",
};

/** How well a regime row is sourced. Shape and word carry the meaning; colour does not. */
export function StatusBadge({ status }: { readonly status: SourceStatus }) {
  return (
    <span className={`status status-${status}`} title={STATUS_TITLE[status]}>
      <span aria-hidden="true">{STATUS_GLYPH[status]}</span> {status}
    </span>
  );
}

const URL_PATTERN = /(https:\/\/[^\s;,]+)/g;

/** Source text from regimes.json, with any https:// address turned into a link. */
export function SourceText({ text }: { readonly text: string }) {
  const parts = text.split(URL_PATTERN);
  return (
    <span className="source-text">
      {parts.map((part, index) =>
        part.startsWith("https://") ? (
          <a key={`${part}-${index}`} href={part} target="_blank" rel="noopener noreferrer">{part.replace("https://", "")}</a>
        ) : (
          part
        ),
      )}
    </span>
  );
}

type SectionProps = { id: string; eyebrow?: string; title: string; lead?: ReactNode; children: ReactNode };

/**
 * A page section with a real heading that the browser outline and screen readers can use.
 * The heading sits on the left and its short description on the right, so the head uses the full width.
 */
export function Section({ id, eyebrow, title, lead, children }: SectionProps) {
  return (
    <section className="section" aria-labelledby={id}>
      <div className={lead ? "section-head has-lead" : "section-head"}>
        <div>
          {eyebrow && <p className="eyebrow">{eyebrow}</p>}
          <h2 id={id}>{title}</h2>
        </div>
        {lead && <p className="section-lead">{lead}</p>}
      </div>
      <div className="section-body">{children}</div>
    </section>
  );
}

/** Scrolls to an element and moves keyboard focus there. Used instead of #fragment links, which HashRouter would read as routes. */
export function jumpTo(id: string): void {
  const target = document.getElementById(id);
  if (!target) return;
  target.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
  if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
  target.focus({ preventScroll: true });
}
