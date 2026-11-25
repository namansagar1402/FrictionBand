import { Link } from "react-router-dom";
import { useLoadedData } from "../data/DataContext";
import type { SiteData } from "../data/types";
import { formatDate } from "../lib/format";
import { BrandMark, NAV } from "./SiteHeader";

export const FOOTER_NOTICE =
  "Educational and research use only. Not investment advice. Derived statistics only; data source: NSE.";

function range(from: string, to: string): string {
  return `${formatDate(from)} to ${formatDate(to)}`;
}

/** Where the numbers come from and what they cover, read from meta.json and regimes.json. */
function DataFacts({ data }: { readonly data: SiteData }) {
  const { meta, regimes } = data;
  return (
    <div>
      <h2 className="footer-heading">Data</h2>
      <dl className="footer-facts">
        <div><dt>Source</dt><dd>{meta.source}</dd></div>
        <div><dt>Test A covers</dt><dd className="num">{range(meta.test_a.from, meta.test_a.to)}</dd></div>
        <div><dt>Test B covers</dt><dd className="num">{range(meta.test_b.from, meta.test_b.to)}</dd></div>
        <div><dt>Cost table from</dt><dd className="num">{formatDate(regimes.coverage_from)}</dd></div>
        <div><dt>Generated</dt><dd className="num">{formatDate(meta.generated)}</dd></div>
      </dl>
    </div>
  );
}

/** The page footer. It ends every page, and the notice is shown even if the data files failed to load. */
export function SiteFooter() {
  const data = useLoadedData();
  return (
    <footer className="site-footer">
      <div className="container site-footer-grid">
        <div className="site-footer-about">
          <Link to="/" className="brand" aria-label="FrictionBand, overview">
            <BrandMark />
            <span className="brand-name">FrictionBand</span>
          </Link>
          <p>
            A B.Tech research project on India&rsquo;s Securities Transaction Tax and the one-sided marks it
            leaves in index-option and index-futures prices.
          </p>
        </div>
        {data && <DataFacts data={data} />}
        <nav aria-label="Footer">
          <h2 className="footer-heading">Pages</h2>
          <ul className="footer-links">
            {NAV.map((item) => (
              <li key={item.to}><Link to={item.to}>{item.label}</Link></li>
            ))}
          </ul>
        </nav>
      </div>
      <div className="container">
        <div className="site-footer-notice">
          <p>{FOOTER_NOTICE}</p>
        </div>
      </div>
    </footer>
  );
}
