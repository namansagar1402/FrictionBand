/**
 * Display settings that live on <html>: the colour theme and presentation mode.
 * They are applied before React renders so charts read the right tokens on first paint.
 */

export type ThemeMode = "light" | "dark";

const THEME_KEY = "frictionband-theme";
const DARK_QUERY = "(prefers-color-scheme: dark)";

export function storedTheme(): ThemeMode | null {
  try {
    const value = window.localStorage.getItem(THEME_KEY);
    return value === "light" || value === "dark" ? value : null;
  } catch {
    // Storage can be blocked (private windows, file:// pages). Falling back to the system theme is correct.
    return null;
  }
}

export function rememberTheme(mode: ThemeMode): void {
  try {
    window.localStorage.setItem(THEME_KEY, mode);
  } catch {
    // Same case as above: the choice still applies for this visit, it just is not remembered.
  }
}

export function systemTheme(): ThemeMode {
  return window.matchMedia(DARK_QUERY).matches ? "dark" : "light";
}

export function applyTheme(mode: ThemeMode): void {
  document.documentElement.dataset.theme = mode;
}

export function onSystemThemeChange(listener: (mode: ThemeMode) => void): () => void {
  const query = window.matchMedia(DARK_QUERY);
  const handle = (event: MediaQueryListEvent): void => listener(event.matches ? "dark" : "light");
  query.addEventListener("change", handle);
  return () => query.removeEventListener("change", handle);
}

/** ?present=1 may sit before the hash (index.html?present=1#/) or inside it (#/evidence?present=1). */
export function presentRequested(location: Pick<Location, "search" | "hash"> = window.location): boolean {
  const hashQuery = location.hash.includes("?") ? location.hash.slice(location.hash.indexOf("?")) : "";
  return [location.search, hashQuery].some((query) => new URLSearchParams(query).get("present") === "1");
}

export function applyPresent(on: boolean): void {
  if (on) document.documentElement.dataset.present = "1";
  else delete document.documentElement.dataset.present;
}

export function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
