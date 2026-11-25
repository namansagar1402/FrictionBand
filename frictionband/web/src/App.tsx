import { HashRouter, Link, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/ErrorPanel";
import { Layout } from "./components/Layout";
import { DataGate, DataProvider } from "./data/DataContext";
import { Costs } from "./pages/Costs";
import { Evidence } from "./pages/Evidence";
import { Methods } from "./pages/Methods";
import { Overview } from "./pages/Overview";

function NotFound() {
  return (
    <section className="not-found">
      <p className="eyebrow">Not found</p>
      <h1>There is no page at this address</h1>
      <p className="lede"><Link to="/" className="arrow-link">Go to the overview</Link></p>
    </section>
  );
}

/**
 * HashRouter keeps every route inside index.html, so the built site works from any folder.
 * The data provider sits above the frame so the footer can show coverage dates; the gate keeps pages
 * from rendering until the files have passed their checks.
 */
export function App() {
  return (
    <HashRouter>
      <DataProvider>
        <Layout>
          <ErrorBoundary>
            <DataGate>
              <Routes>
                <Route path="/" element={<Overview />} />
                <Route path="/evidence" element={<Evidence />} />
                <Route path="/costs" element={<Costs />} />
                <Route path="/methods" element={<Methods />} />
                <Route path="*" element={<NotFound />} />
              </Routes>
            </DataGate>
          </ErrorBoundary>
        </Layout>
      </DataProvider>
    </HashRouter>
  );
}
