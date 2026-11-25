import { Section, SourceText, StatusBadge } from "../../components/bits";
import { DataTable, type Column } from "../../components/DataTable";
import type { Regimes } from "../../data/types";
import { SERIES_KEYS } from "../../lib/costs";
import { formatDate } from "../../lib/format";
import { SERIES_LABEL, seriesRows, type RegimeRow } from "../../lib/regimeText";

const COLUMNS: readonly Column<RegimeRow>[] = [
  { header: "Charge", cell: (row) => SERIES_LABEL[row.key], wide: true },
  { header: "From", cell: (row) => formatDate(row.effective_from), numeric: true },
  { header: "Rates", cell: (row) => row.rates, wide: true },
  { header: "Status", cell: (row) => <StatusBadge status={row.status} /> },
  { header: "Source", cell: (row) => <SourceText text={row.source} /> },
];

/** Every row of regimes.json, with its source and how well it is sourced. */
export function RegimeTable({ regimes }: { readonly regimes: Regimes }) {
  const rows = SERIES_KEYS.flatMap((key) => seriesRows(regimes, key));
  const counts = { verified: 0, secondary: 0, unverified: 0 };
  for (const row of rows) counts[row.status] += 1;
  return (
    <Section
      id="regimes" eyebrow="Regime table" title="Statutory rates, sources and status"
      lead={`${regimes.market}, from ${formatDate(regimes.coverage_from)}. A row applies from its date until the next row of the same charge.`}
    >
      <DataTable
        caption={`${rows.length} rows: ${counts.verified} verified, ${counts.secondary} secondary, ${counts.unverified} unverified.`}
        columns={COLUMNS} rows={rows} rowKey={(row) => `${row.key}-${row.effective_from}`}
      />
      <ul className="status-key">
        <li><StatusBadge status="verified" /> read in a primary document this project could open</li>
        <li><StatusBadge status="secondary" /> taken from a broker bulletin or another secondary source</li>
        <li><StatusBadge status="unverified" /> recalled or inferred; confirm against the circular before relying on it</li>
      </ul>
    </Section>
  );
}
