import { SourceText, StatusBadge } from "../../components/bits";
import { DataTable, type Column } from "../../components/DataTable";
import { StatCard, StatGrid } from "../../components/Stat";
import type { DatedEntry, SeriesKey } from "../../data/types";
import { SERIES_KEYS, type CostBreakdown, type CostLine } from "../../lib/costs";
import { formatDate, formatNumber, formatRate, formatRupees } from "../../lib/format";
import { SERIES_LABEL, SERIES_WHO_PAYS } from "../../lib/regimeText";

const LINE_COLUMNS: readonly Column<CostLine>[] = [
  { header: "Charge", cell: (line) => line.label, wide: true },
  { header: "Rate", cell: (line) => (line.rate === null ? "flat" : formatRate(line.rate)), numeric: true },
  { header: "Applied to", cell: (line) => line.baseLabel, wide: true },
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
      <StatGrid compact>
        <StatCard label="Quantity" value={`${formatNumber(input.quantity, 0)} units`} />
        <StatCard label={input.side === "exercise" ? "Traded turnover" : "Turnover"} value={formatRupees(turnover)} />
        <StatCard label="Of which tax (STT)" value={formatRupees(stt)} />
        <StatCard emphasis label="Total cost" value={formatRupees(breakdown.total)} />
      </StatGrid>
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
  { header: "Charge", cell: (row) => SERIES_LABEL[row.key], wide: true },
  { header: "Who pays", cell: (row) => SERIES_WHO_PAYS[row.key], wide: true },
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
