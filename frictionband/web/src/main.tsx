import "@fontsource/ibm-plex-sans/latin-400.css";
import "@fontsource/ibm-plex-sans/latin-500.css";
import "@fontsource/ibm-plex-sans/latin-600.css";
// latin-ext carries the rupee sign (U+20B9); browsers fetch it only when a page uses it.
import "@fontsource/ibm-plex-sans/latin-ext-400.css";
import "@fontsource/ibm-plex-sans/latin-ext-600.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-ext-400.css";
import "@fontsource/ibm-plex-mono/latin-ext-500.css";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/layout.css";
import "./styles/components.css";
import "./styles/pages.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { initialSettings, SettingsProvider } from "./app/SettingsContext";

const root = document.getElementById("root");
if (!root) throw new Error("index.html is missing its #root element.");

// Theme and presentation mode are written to <html> before the first render.
const settings = initialSettings();

createRoot(root).render(
  <StrictMode>
    <SettingsProvider initialTheme={settings.theme} initialPresent={settings.present}>
      <App />
    </SettingsProvider>
  </StrictMode>,
);
