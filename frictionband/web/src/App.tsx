import { HashRouter, Link, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/ErrorPanel";
import { Layout } from "./components/Layout";
import { DataProvider } from "./data/DataContext";
import { Costs } from "./pages/Costs";
import { Evidence } from "./pages/Evidence";
import { Methods } from "./pages/Methods";
import { Overview } from "./pages/Overview";

function NotFound() {
  return (
    <section className="section">
      <p className="eyebrow">Not found</p>
      <h1>There is no page at this address</h1>
      <p className="lead"><Link to="/">Go to the overview</Link></p>
    </section>
  );
}

/** HashRouter keeps every route inside index.html, so the built site works from any folder. */
export function App() {
  return (
    <HashRouter>
      <Layout>
        <ErrorBoundary>
          <DataProvider>
            <Routes>
              <Route path="/" element={<Overview />} />
              <Route path="/evidence" element={<Evidence />} />
              <Route path="/costs" element={<Costs />} />
              <Route path="/methods" element={<Methods />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </DataProvider>
        </ErrorBoundary>
      </Layout>
    </HashRouter>
  );
}
