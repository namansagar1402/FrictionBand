import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ErrorPanel } from "../components/ErrorPanel";
import { loadSiteData } from "./load";
import type { SiteData } from "./types";

type LoadState =
  | { readonly status: "loading" }
  | { readonly status: "failed"; readonly message: string }
  | { readonly status: "ready"; readonly data: SiteData };

const DataContext = createContext<SiteData | null>(null);

/** Loads the four data files once. Until they pass their checks, pages are not rendered at all. */
export function DataProvider({ children }: { readonly children: ReactNode }) {
  const [state, setState] = useState<LoadState>({ status: "loading" });

  useEffect(() => {
    let cancelled = false;
    loadSiteData()
      .then((data) => {
        if (!cancelled) setState({ status: "ready", data });
      })
      .catch((cause: unknown) => {
        const message = cause instanceof Error ? cause.message : String(cause);
        if (!cancelled) setState({ status: "failed", message });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (state.status === "loading") {
    return <p className="loading" role="status">Reading the data files…</p>;
  }
  if (state.status === "failed") {
    return (
      <ErrorPanel
        title="The data could not be loaded"
        message={state.message}
        hints={[
          "The site reads public/data/*.json with relative URLs; open it through a web server (npm run preview), not as a file:// page.",
          "If a file was regenerated, its shape must match src/data/types.ts. The message above names the exact field.",
        ]}
      />
    );
  }
  return <DataContext.Provider value={state.data}>{children}</DataContext.Provider>;
}

export function useSiteData(): SiteData {
  const data = useContext(DataContext);
  if (!data) throw new Error("useSiteData must be used inside <DataProvider>.");
  return data;
}
