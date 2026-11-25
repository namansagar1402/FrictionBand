import { useEffect, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import { jumpTo } from "./bits";
import { SiteFooter } from "./SiteFooter";
import { SiteHeader } from "./SiteHeader";

/** Returns to the top of the page on every route change. */
function useRouteReset(): void {
  const { pathname } = useLocation();
  useEffect(() => {
    // "instant": a new page should start at its top, not glide there from the old scroll position.
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
  }, [pathname]);
}

/** Page frame: sticky header with navigation, the page itself, and the footer that carries the notice. */
export function Layout({ children }: { readonly children: ReactNode }) {
  useRouteReset();
  return (
    <>
      <button type="button" className="skip-link" onClick={() => jumpTo("main")}>Skip to content</button>
      <SiteHeader />
      <main id="main" className="page" tabIndex={-1}>
        {children}
      </main>
      <SiteFooter />
    </>
  );
}
