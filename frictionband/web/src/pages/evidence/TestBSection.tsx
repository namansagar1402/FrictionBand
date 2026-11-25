import { GapChart, sameUpperBound } from "../../charts/GapChart";
import { Section } from "../../components/bits";
import { DataTable, type Column } from "../../components/DataTable";
import { Figure } from "../../components/Figure";
import type { GapDay, Regimes, TestB } from "../../data/types";
import { regimeOn } from "../../lib/costs";
import { addDays } from "../../lib/dates";
import { formatDate, formatNumber, formatRate, formatSigned } from "../../lib/format";
import { median } from "../../lib/stats";
import { gapLegend } from "./legends";

interface QuantileLine {
  readonly label: string;
  readonly n: string;
  readonly values: readonly (number | null)[];
}

const QUANTILE_HEADERS = ["Mean", "10th pct", "20th pct", "Median", "80th pct", "90th pct"] as const;

const DAY_COLUMNS: readonly Column<GapDay>[] = [
  { header: "Date", cell: (row) => formatDate(row.d) },
  { header: "Period", cell: (row) => (row.period === "pre" ? "before" : "after") },
  { header: "Gap (pts)", cell: (row) => formatSigned(row.gap), numeric: true },
  { header: "Spread across strikes", cell: (row) => formatNumber(row.iqr), numeric: true },
  { header: "Days to expiry", cell: (row) => String(row.dte), numeric: true },
  { header: "Expiry", cell: (row) => formatDate(row.expiry), numeric: true },
];

function quantileLines(testB: TestB): readonly QuantileLine[] {
  const { pre, post } = testB.quantiles;
  const row = (q: typeof pre): number[] => [q.mean, q.p10, q.p20, q.p50, q.p80, q.p90];
  return [
    { label: "Before", n: String(pre.n), values: row(pre) },
    { label: "After", n: String(post.n), values: row(post) },
    { label: "Shift", n: "", values: [null, null, testB.shift.p20, testB.shift.p50, testB.shift.p80, null] },
  ];
}

type Props = { testB: TestB; regimes: Regimes };

/** Test B: the 2026 rise in futures STT. One event and noisy days, so it is labelled suggestive throughout. */
export function TestBSection({ testB, regimes }: Props) {
  const before = regimeOn(regimes, addDays(testB.event, -1)).stt.futures_sale;
  const after = regimeOn(regimes, testB.event).stt.futures_sale;
  const points = (after - before) * testB.reference_level;
  const spread = (period: GapDay["period"]): number =>
    median(testB.days.filter((day) => day.period === period).map((day) => day.iqr));
  const belowZero = testB.days.filter((day) => day.gap < 0).length;
  const lines = quantileLines(testB);
  const columns: readonly Column<QuantileLine>[] = [
    { header: "Period", cell: (row) => row.label },
    { header: "Days", cell: (row) => row.n, numeric: true },
    ...QUANTILE_HEADERS.map((header, index): Column<QuantileLine> => ({
      header, numeric: true,
      cell: (row) => { const value = row.values[index]; return value === null || value === undefined ? "" : formatSigned(value); },
    })),
  ];
  const taxed = testB.bounds_long_side_taxed;

  return (
    <Section
      id="test-b" eyebrow="Test B · suggestive only" title="The futures tax and the synthetic forward, 2026"
      lead={<>
        On {formatDate(testB.event)} the tax on selling a future rose from {formatRate(before)} to {formatRate(after)}{" "}
        of notional, about {formatNumber(points, 1)} points at Nifty {formatNumber(testB.reference_level, 0)}. A long
        call and a short put at one strike build the same forward out of options, which are taxed far more lightly.
      </>}
    >
      <p className="callout callout-caution" role="note">
        <strong><span aria-hidden="true">△ </span>Suggestive, not established.</strong> {testB.quantiles.pre.n} days before, {testB.quantiles.post.n}{" "}
        after, large day-to-day noise and a single event. No placebo-date test has been run on this series.
      </p>
      <Figure
        title="Nifty future minus option-implied forward, daily"
        subtitle={`Points, scaled to Nifty ${formatNumber(testB.reference_level, 0)}. Lines are statutory bounds under two readings of the law.`}
        legend={gapLegend(sameUpperBound(testB))}
        table={<DataTable caption="Daily gap." columns={DAY_COLUMNS} rows={testB.days} rowKey={(row) => row.d} scroll />}
        note={<>
          The future closed below the forward on {belowZero} of {testB.days.length} days. The lower part of the
          distribution moved by {formatSigned(testB.shift.p20, 1)} points and the upper part by{" "}
          {formatSigned(testB.shift.p80, 1)}; the 20th percentiles sit close to the lower bound drawn for a taxed long
          side ({formatSigned(taxed.pre[0], 1)}, then {formatSigned(taxed.post[0], 1)}). No days between{" "}
          {formatDate(testB.days.filter((day) => day.period === "pre").at(-1)?.d ?? testB.event)} and{" "}
          {formatDate(testB.days.find((day) => day.period === "post")?.d ?? testB.event)} are in the sample.
        </>}
      >
        <GapChart testB={testB} eventLabel={`futures tax ${formatRate(before)} → ${formatRate(after)}`} />
      </Figure>

      <div className="split">
        <div>
          <h3 className="sub-heading">Before and after</h3>
          <DataTable caption="Distribution of the daily gap, in points." columns={columns} rows={lines} rowKey={(row) => row.label} />
        </div>
        <div>
          <h3 className="sub-heading">Why this is only suggestive</h3>
          <ul className="plain-list">
            <li>One event. The same shift could come from anything else that changed in spring 2026.</li>
            <li>
              The gap moves by several points from one day to the next, and strikes disagreed more after the change:
              the median spread across strikes went from {formatNumber(spread("pre"))} to {formatNumber(spread("post"))} points.
            </li>
            <li>
              Which set of bounds applies depends on a point of law that is unconfirmed: whether a long future held to
              expiry pays the tax at final settlement.
            </li>
            <li>Closing prices are last-half-hour averages, so the future and the options are not quoted at the same instant.</li>
          </ul>
        </div>
      </div>
    </Section>
  );
}
