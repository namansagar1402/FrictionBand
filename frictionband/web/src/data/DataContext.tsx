import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ErrorPanel } from "../components/ErrorPanel";
import { loadSiteData } from "./load";
import type { SiteData } from "./types";

type LoadState =
  | { readonly status: "loading" }
  | { readonly status: "failed"; readonly message: string }
  | { readonly status: "ready"; readonly data: SiteData };

const DataContext = createContext<LoadState>({ status: "loading" });

/** Loads the four data files once and shares the outcome with everything below it. */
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

  return <DataContext.Provider value={state}>{children}</DataContext.Provider>;
}

/** Until the files pass their checks, pages are not rendered at all: a status line or the failure is shown instead. */
export function DataGate({ children }: { readonly children: ReactNode }) {
  const state = useContext(DataContext);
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
  return <>{children}</>;
}

/** The checked data. Pages call this; they only render inside <DataGate>, after the files have loaded. */
export function useSiteData(): SiteData {
  const state = useContext(DataContext);
  if (state.status !== "ready") throw new Error("useSiteData must be used inside <DataGate>, after the data has loaded.");
  return state.data;
}

/** The data if it has loaded, otherwise null. For the page frame (the footer), which renders either way. */
export function useLoadedData(): SiteData | null {
  const state = useContext(DataContext);
  return state.status === "ready" ? state.data : null;
}
