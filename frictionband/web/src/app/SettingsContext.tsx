import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  applyPresent, applyTheme, onSystemThemeChange, presentRequested, rememberTheme, storedTheme,
  systemTheme, type ThemeMode,
} from "./settings";

interface Settings {
  readonly theme: ThemeMode;
  readonly toggleTheme: () => void;
  /** True when ?present=1 was given: type and charts are scaled up for a projector. */
  readonly present: boolean;
}

const SettingsContext = createContext<Settings | null>(null);

interface SettingsProviderProps {
  readonly initialTheme: ThemeMode;
  readonly initialPresent: boolean;
  readonly children: ReactNode;
}

export function SettingsProvider({ initialTheme, initialPresent, children }: SettingsProviderProps) {
  const [theme, setTheme] = useState<ThemeMode>(initialTheme);
  const [present, setPresent] = useState(initialPresent);

  // The attribute is written before setState so that charts re-rendering on the
  // new state read the new CSS tokens, not the old ones.
  const toggleTheme = useCallback(() => {
    const next: ThemeMode = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next);
    rememberTheme(next);
    setTheme(next);
  }, []);

  useEffect(
    () => onSystemThemeChange((mode) => {
      if (storedTheme() !== null) return;
      applyTheme(mode);
      setTheme(mode);
    }),
    [],
  );

  // Presentation mode is sticky for the visit: following a link must not switch it off.
  useEffect(() => {
    const check = (): void => {
      if (!presentRequested()) return;
      applyPresent(true);
      setPresent(true);
    };
    window.addEventListener("hashchange", check);
    return () => window.removeEventListener("hashchange", check);
  }, []);

  const value = useMemo(() => ({ theme, toggleTheme, present }), [theme, toggleTheme, present]);
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings(): Settings {
  const settings = useContext(SettingsContext);
  if (!settings) throw new Error("useSettings must be used inside <SettingsProvider>.");
  return settings;
}

export function initialSettings(): { theme: ThemeMode; present: boolean } {
  const theme = storedTheme() ?? systemTheme();
  const present = presentRequested();
  applyTheme(theme);
  applyPresent(present);
  return { theme, present };
}
