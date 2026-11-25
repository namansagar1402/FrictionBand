import { DataTable, type Column } from "../../components/DataTable";
import type { ComparedLine, RegimeComparison } from "../../lib/costs";
import { formatDate, formatRupees } from "../../lib/format";
import { SERIES_LABEL } from "../../lib/regimeText";

function signedRupees(value: number): string {
  if (value === 0) return formatRupees(0);
  return `${value > 0 ? "+" : ""}${formatRupees(value)}`;
}

const COLUMNS: readonly Column<ComparedLine>[] = [
  { header: "Charge", wide: true, cell: (line) => (line.changed ? <><span aria-hidden="true">▸ </span>{line.label} <span className="tag">changed</span></> : line.label) },
  { header: "Previous regime", cell: (line) => formatRupees(line.before), numeric: true },
  { header: "This date", cell: (line) => formatRupees(line.after), numeric: true },
  { header: "Change", cell: (line) => (line.changed ? signedRupees(line.delta) : "no change"), numeric: true },
];

type Props = { comparison: RegimeComparison | null; date: string };

/** The same order priced on the last day of the previous regime, with the lines that moved marked. */
export function ComparePanel({ comparison, date }: Props) {
  if (!comparison) {
    return <p className="callout">No earlier regime exists in the table before {formatDate(date)}, so there is nothing to compare.</p>;
  }
  const { before, after, changedSeries } = comparison;
  const movedLines = comparison.lines.filter((line) => line.changed).length;
  const names = changedSeries.map((key) => SERIES_LABEL[key]).join(", ");
  return (
    <div className="split is-aside-first">
      <p className="compare-reading">
        The most recent change before this date took effect on <strong>{formatDate(comparison.changeDate)}</strong>.
        Rows that changed: <strong>{names || "none"}</strong>. Below, the same order is priced on{" "}
        {formatDate(comparison.previousDate)}, the last day of the previous regime.
        {movedLines === 0 && " None of the changed rates applies to this order, so its cost is the same."}
      </p>
      <DataTable
        caption={`Same order on ${formatDate(comparison.previousDate)} and on ${formatDate(date)}.`}
        columns={COLUMNS} rows={comparison.lines} rowKey={(line) => line.key}
        isMarked={(line) => line.changed}
        footer={
          <tr className="total-row">
            <th scope="row">Total</th>
            <td className="num">{formatRupees(before.total)}</td>
            <td className="num">{formatRupees(after.total)}</td>
            <td className="num">{signedRupees(after.total - before.total)}</td>
          </tr>
        }
      />
    </div>
  );
}
