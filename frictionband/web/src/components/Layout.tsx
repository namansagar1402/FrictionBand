import { useEffect, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useSettings } from "../app/SettingsContext";
import { jumpTo } from "./bits";

export const FOOTER_NOTICE =
  "Educational and research use only. Not investment advice. Derived statistics only; data source: NSE.";

const NAV = [
  { to: "/", label: "Overview" },
  { to: "/evidence", label: "Evidence" },
  { to: "/costs", label: "Costs" },
  { to: "/methods", label: "Methods" },
] as const;

function ThemeToggle() {
  const { theme, toggleTheme } = useSettings();
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button type="button" className="theme-toggle" onClick={toggleTheme} aria-label={`Switch to ${next} theme`}>
      <span className="theme-toggle-glyph" aria-hidden="true">{theme === "dark" ? "◐" : "◑"}</span>
      <span>{theme === "dark" ? "Dark" : "Light"}</span>
    </button>
  );
}

/** Returns to the top of the page on every route change. */
function useRouteReset(): void {
  const { pathname } = useLocation();
  useEffect(() => {
    // "instant": a new page should start at its top, not glide there from the old scroll position.
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, [pathname]);
}

/** Page frame: header with navigation, the page itself, and the fixed notice. */
export function Layout({ children }: { readonly children: ReactNode }) {
  useRouteReset();
  return (
    <>
      <button type="button" className="skip-link" onClick={() => jumpTo("main")}>Skip to content</button>
      <header className="site-header">
        <div className="site-header-inner">
          <Link to="/" className="wordmark" aria-label="FrictionBand, overview">
            <span className="wordmark-glyph" aria-hidden="true"><i /><i /></span>
            <span>FrictionBand</span>
          </Link>
          <nav aria-label="Main">
            <ul className="nav-list">
              {NAV.map((item) => (
                <li key={item.to}>
                  <NavLink to={item.to} end={item.to === "/"} className="nav-link">
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <ThemeToggle />
        </div>
      </header>
      <main id="main" className="page" tabIndex={-1}>
        {children}
      </main>
      <footer className="notice-bar" role="contentinfo">
        <p>{FOOTER_NOTICE}</p>
      </footer>
    </>
  );
}
