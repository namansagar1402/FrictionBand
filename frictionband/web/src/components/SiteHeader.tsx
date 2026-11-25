import { Link, NavLink } from "react-router-dom";
import { useSettings } from "../app/SettingsContext";

export const NAV = [
  { to: "/", label: "Overview" },
  { to: "/evidence", label: "Evidence" },
  { to: "/costs", label: "Costs" },
  { to: "/methods", label: "Methods" },
] as const;

/** The mark: a price (the dot) held between a taxed bound and an untaxed one. Same drawing as the favicon. */
export function BrandMark() {
  return (
    <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect className="brand-mark-tile" width="32" height="32" rx="7" />
      <rect className="brand-mark-taxed" x="6" y="8.5" width="20" height="3.5" rx="1.75" />
      <rect className="brand-mark-untaxed" x="6" y="20" width="20" height="3.5" rx="1.75" />
      <circle className="brand-mark-dot" cx="16" cy="16" r="2.1" />
    </svg>
  );
}

function SunIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      <path d="M20 14.2A8 8 0 0 1 9.8 4a8 8 0 1 0 10.2 10.2Z" />
    </svg>
  );
}

/** Icon button. The icon shows the theme in use; the label says what pressing it does. */
function ThemeToggle() {
  const { theme, toggleTheme } = useSettings();
  const next = theme === "dark" ? "light" : "dark";
  const label = `Switch to ${next} theme`;
  return (
    <button type="button" className="theme-toggle" onClick={toggleTheme} aria-label={label} title={label}>
      {theme === "dark" ? <MoonIcon /> : <SunIcon />}
    </button>
  );
}

/** Sticky site header: brand lockup, main navigation, theme toggle, and the two-colour rule beneath. */
export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="container site-header-inner">
        <Link to="/" className="brand" aria-label="FrictionBand, overview">
          <BrandMark />
          <span className="brand-text">
            <span className="brand-name">FrictionBand</span>
            <span className="brand-desc">Transaction tax in index derivatives</span>
          </span>
        </Link>
        <nav aria-label="Main">
          <ul className="nav-list">
            {NAV.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} end={item.to === "/"} className="nav-link">{item.label}</NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <ThemeToggle />
      </div>
    </header>
  );
}
