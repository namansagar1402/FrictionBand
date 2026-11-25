import { PlaceboHistogram, placeboBins } from "../../charts/PlaceboHistogram";
import { DataTable, type Column } from "../../components/DataTable";
import { Figure } from "../../components/Figure";
import type { PlaceboOutcome, TestA } from "../../data/types";
import { formatDate, formatSigned } from "../../lib/format";
import { PLACEBO_LEGEND } from "./legends";

interface OutcomeView {
  readonly key: string;
  readonly name: string;
  readonly heading: string;
  readonly outcome: PlaceboOutcome;
}

interface BinRow {
  readonly outcome: string;
  readonly from: number;
  readonly to: number;
  readonly count: number;
}

const SUMMARY_COLUMNS: readonly Column<OutcomeView>[] = [
  { header: "Outcome", cell: (row) => row.heading, wide: true },
  { header: "Shift at the real date", cell: (row) => formatSigned(row.outcome.actual), numeric: true },
  { header: "Largest placebo shift", cell: (row) => formatSigned(row.outcome.largest_placebo), numeric: true },
  { header: "On", cell: (row) => formatDate(row.outcome.largest_placebo_date), numeric: true },
  { header: "Placebo dates", cell: (row) => String(row.outcome.n_placebos), numeric: true },
  { header: "Non-overlapping windows", cell: (row) => String(row.outcome.independent_windows), numeric: true },
  { header: "p", cell: (row) => String(row.outcome.p_value), numeric: true },
];

const BIN_COLUMNS: readonly Column<BinRow>[] = [
  { header: "Outcome", cell: (row) => row.outcome, wide: true },
  { header: "Shift from", cell: (row) => formatSigned(row.from), numeric: true },
  { header: "to", cell: (row) => formatSigned(row.to), numeric: true },
  { header: "Placebo dates", cell: (row) => String(row.count), numeric: true },
];

type Props = { placebo: TestA["placebo"]; event: string };

/** Placebo-date test for both outcomes: where the real date falls among dates on which nothing changed. */
export function PlaceboFigure({ placebo, event }: Props) {
  const views: readonly OutcomeView[] = [
    { key: "box", name: "the box share", heading: "Box discount share", outcome: placebo.box_share },
    { key: "oi", name: "the log open-interest gap", heading: "Open interest: log gap, in versus out of the money", outcome: placebo.oi_log_gap },
  ];
  const binRows = views.flatMap((view) =>
    placeboBins(view.outcome).map((bin): BinRow => ({ outcome: view.heading, from: bin.x0, to: bin.x1, count: bin.count })));
  const box = placebo.box_share;
  const ranksFirst = views.every((view) => Math.abs(view.outcome.largest_placebo) < Math.abs(view.outcome.actual));

  return (
    <Figure
      title="Does any other date look like this?"
      subtitle={<>
        For every candidate break date, the mean of the {placebo.window} expiry dates before minus the mean of the{" "}
        {placebo.window} after. Candidates whose windows would straddle {formatDate(event)} are left out.
      </>}
      legend={PLACEBO_LEGEND}
      table={<>
        <DataTable caption="Placebo-date test, both outcomes." columns={SUMMARY_COLUMNS} rows={views} rowKey={(row) => row.key} />
        <DataTable caption="Histogram counts." columns={BIN_COLUMNS} rows={binRows} rowKey={(row) => `${row.outcome}-${row.from}`} scroll />
      </>}
      note={<>
        p = (1 + placebo shifts at least as large as the real one) / (1 + {box.n_placebos}).{" "}
        {ranksFirst
          ? `No placebo shift is as large as the real one in either outcome, so the real date ranks first and p = ${box.p_value}, the smallest value this test can return.`
          : `Here p = ${box.p_value} for the box share and ${placebo.oi_log_gap.p_value} for open interest.`}{" "}
        Placebo windows overlap heavily: only {box.independent_windows} of them are non-overlapping, and that is the
        honest count of independent comparisons.
      </>}
    >
      <div className="chart-pair">
        {views.map((view) => (
          <div key={view.key}>
            <h4 className="chart-pair-title">{view.heading}</h4>
            <p className="chart-pair-sub num">
              real {formatSigned(view.outcome.actual)} · largest placebo {formatSigned(view.outcome.largest_placebo)}{" "}
              ({formatDate(view.outcome.largest_placebo_date)})
            </p>
            <PlaceboHistogram outcome={view.outcome} outcomeName={view.name} />
          </div>
        ))}
      </div>
    </Figure>
  );
}
