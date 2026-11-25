import { useEffect, useState, type ReactNode } from "react";
import { jumpTo } from "./bits";

export interface TocItem {
  /** The id of the section heading to jump to. */
  readonly id: string;
  readonly label: string;
}

/** Share of the viewport height, from the top, that a heading must pass to count as the current section. */
const READING_LINE = 0.3;

/** The id of the section being read, for marking it in the sidebar. Recomputed at most once per frame. */
export function useActiveSection(items: readonly TocItem[]): string | null {
  const [active, setActive] = useState<string | null>(items[0]?.id ?? null);

  useEffect(() => {
    let frame = 0;
    const measure = (): void => {
      frame = 0;
      const line = window.innerHeight * READING_LINE;
      let current = items[0]?.id ?? null;
      for (const item of items) {
        const heading = document.getElementById(item.id);
        if (heading && heading.getBoundingClientRect().top <= line) current = item.id;
      }
      setActive(current);
    };
    const schedule = (): void => {
      if (frame === 0) frame = window.requestAnimationFrame(measure);
    };
    measure();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      if (frame !== 0) window.cancelAnimationFrame(frame);
    };
  }, [items]);

  return active;
}

type TocSidebarProps = { title: string; items: readonly TocItem[] };

/**
 * Sticky "on this page" navigation for a long page, with the section being read marked.
 * Buttons, not #fragment links: HashRouter would read a fragment as a route.
 */
export function TocSidebar({ title, items }: TocSidebarProps) {
  const active = useActiveSection(items);
  return (
    <nav className="toc-sidebar" aria-label={title}>
      <p className="eyebrow toc-sidebar-title">{title}</p>
      <ol className="toc-list">
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button" className="toc-link" aria-current={item.id === active ? "location" : undefined}
              onClick={() => jumpTo(item.id)}
            >
              {item.label}
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );
}

export interface ContentsItem extends TocItem {
  /** A short fact about the section, shown on the right of its row. */
  readonly note?: ReactNode;
}

/** Numbered contents for a header panel: each row jumps to its section and says what is in it. */
export function ContentsList({ items }: { readonly items: readonly ContentsItem[] }) {
  return (
    <ol className="contents-list">
      {items.map((item) => (
        <li key={item.id}>
          <button type="button" className="contents-link" onClick={() => jumpTo(item.id)}>
            <span className="contents-label">{item.label}</span>
            {item.note && <span className="contents-note">{item.note}</span>}
          </button>
        </li>
      ))}
    </ol>
  );
}
