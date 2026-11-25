import { SourceText, StatusBadge } from "../../components/bits";
import { DataTable, type Column } from "../../components/DataTable";
import type { DatedEntry, SeriesKey } from "../../data/types";
import { SERIES_KEYS, type CostBreakdown, type CostLine } from "../../lib/costs";
import { formatDate, formatNumber, formatRate, formatRupees } from "../../lib/format";
import { SERIES_LABEL, SERIES_WHO_PAYS } from "../../lib/regimeText";

const LINE_COLUMNS: readonly Column<CostLine>[] = [
  { header: "Charge", cell: (line) => line.label },
  { header: "Rate", cell: (line) => (line.rate === null ? "flat" : formatRate(line.rate)), numeric: true },
  { header: "Applied to", cell: (line) => line.baseLabel },
  { header: "Base", cell: (line) => formatRupees(line.base), numeric: true },
  { header: "Amount", cell: (line) => formatRupees(line.amount), numeric: true },
];

/** Itemised statutory cost of the order, line by line, with totals. */
export function BreakdownTable({ breakdown }: { readonly breakdown: CostBreakdown }) {
  const { input, turnover } = breakdown;
  const perUnit = input.quantity > 0 ? breakdown.total / input.quantity : 0;
  const stt = breakdown.total - breakdown.totalExcludingStt;
  return (
    <>
      <dl className="summary-strip">
        <div><dt>Quantity</dt><dd className="num">{formatNumber(input.quantity, 0)} units</dd></div>
        <div><dt>{input.side === "exercise" ? "Traded turnover" : "Turnover"}</dt><dd className="num">{formatRupees(turnover)}</dd></div>
        <div><dt>Of which tax (STT)</dt><dd className="num">{formatRupees(stt)}</dd></div>
        <div className="summary-total"><dt>Total cost</dt><dd className="num">{formatRupees(breakdown.total)}</dd></div>
      </dl>
      <DataTable
        caption={`Itemised cost on ${formatDate(input.date)}. Shown to two decimals; totals add the unrounded amounts.`}
        columns={LINE_COLUMNS} rows={breakdown.lines} rowKey={(line) => line.key}
        footer={<>
          <tr><th scope="row" colSpan={4}>Total excluding STT</th><td className="num">{formatRupees(breakdown.totalExcludingStt)}</td></tr>
          <tr className="total-row"><th scope="row" colSpan={4}>Total</th><td className="num">{formatRupees(breakdown.total)}</td></tr>
          <tr><th scope="row" colSpan={4}>Per unit</th><td className="num">{formatRupees(perUnit)}</td></tr>
        </>}
      />
    </>
  );
}

interface InForceRow {
  readonly key: SeriesKey;
  readonly entry: DatedEntry;
}

const IN_FORCE_COLUMNS: readonly Column<InForceRow>[] = [
  { header: "Charge", cell: (row) => SERIES_LABEL[row.key] },
  { header: "Who pays", cell: (row) => SERIES_WHO_PAYS[row.key] },
  { header: "In force since", cell: (row) => formatDate(row.entry.effective_from), numeric: true },
  { header: "Status", cell: (row) => <StatusBadge status={row.entry.status} /> },
  { header: "Source", cell: (row) => <SourceText text={row.entry.source} /> },
];

/** The six rows of regimes.json that priced this order, each with its source and how well it is sourced. */
export function RegimeRowsInForce({ breakdown }: { readonly breakdown: CostBreakdown }) {
  const rows = SERIES_KEYS.map((key): InForceRow => ({ key, entry: breakdown.regime[key] }));
  return (
    <DataTable
      caption={`Regime rows in force on ${formatDate(breakdown.input.date)}.`}
      columns={IN_FORCE_COLUMNS} rows={rows} rowKey={(row) => row.key}
    />
  );
}
