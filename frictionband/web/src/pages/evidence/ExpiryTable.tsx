import { DataTable, type Column } from "../../components/DataTable";
import type { ExpiryRow, TestA } from "../../data/types";
import { formatDate, formatNumber, formatPercent, symbolName } from "../../lib/format";

const COLUMNS: readonly Column<ExpiryRow>[] = [
  { header: "Expiry", cell: (row) => formatDate(row.d) },
  { header: "Index", cell: (row) => symbolName(row.s) },
  { header: "Regime", cell: (row) => String(row.regime), numeric: true },
  { header: "Share of two tax charges", cell: (row) => formatNumber(row.share), numeric: true },
  { header: "Box discount (pts)", cell: (row) => formatNumber(row.box), numeric: true },
  { header: "Two tax charges (pts)", cell: (row) => formatNumber(row.two_taxes), numeric: true },
  { header: "Index level", cell: (row) => formatNumber(row.spot), numeric: true },
  { header: "ITM open interest kept", cell: (row) => (row.oi_itm === null ? "n/a" : formatPercent(row.oi_itm)), numeric: true },
  { header: "OTM open interest kept", cell: (row) => (row.oi_otm === null ? "n/a" : formatPercent(row.oi_otm)), numeric: true },
];

/** Every index-expiry behind the Test A charts, as a scrollable table. */
export function ExpiryTable({ testA }: { readonly testA: TestA }) {
  return (
    <DataTable
      caption={`All ${testA.expiries.length} index-expiries. Regime 1: ${testA.regime_labels["1"]}; 2: ${testA.regime_labels["2"]}; 3: ${testA.regime_labels["3"]}.`}
      columns={COLUMNS}
      rows={testA.expiries}
      rowKey={(row) => `${row.d}-${row.s}`}
      scroll
    />
  );
}
