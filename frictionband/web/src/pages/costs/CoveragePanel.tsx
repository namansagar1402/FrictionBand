import { FactList, Panel } from "../../components/PageHeader";
import type { Regimes } from "../../data/types";
import { SERIES_KEYS } from "../../lib/costs";
import { formatDate } from "../../lib/format";
import { SERIES_LABEL, SERIES_WHO_PAYS, seriesRows } from "../../lib/regimeText";

/** The header panel of the costs page: which charges the calculator prices and what the regime table covers. */
export function CoveragePanel({ regimes }: { readonly regimes: Regimes }) {
  const rows = SERIES_KEYS.flatMap((key) => seriesRows(regimes, key));
  const latestChange = rows.reduce((latest, row) => (row.effective_from > latest ? row.effective_from : latest), regimes.coverage_from);
  const verified = rows.filter((row) => row.status === "verified").length;
  return (
    <Panel id="coverage" title="What the calculator covers" note={regimes.market}>
      <ul className="charge-list">
        {SERIES_KEYS.map((key) => (
          <li key={key}>
            <span className="charge-name">{SERIES_LABEL[key]}</span>
            <span className="charge-payer">{SERIES_WHO_PAYS[key]}</span>
          </li>
        ))}
      </ul>
      <FactList
        facts={[
          { label: "Covers trades", value: <span className="num">from {formatDate(regimes.coverage_from)}</span> },
          { label: "Latest change", value: <span className="num">{formatDate(latestChange)}</span> },
          {
            label: "Regime rows",
            value: <span className="num">{rows.length} dated rows, {verified} verified against a primary document</span>,
          },
        ]}
      />
    </Panel>
  );
}
