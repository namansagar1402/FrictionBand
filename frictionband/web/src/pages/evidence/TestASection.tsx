import { useState } from "react";
import { BoxShareChart, type BoxShareMode } from "../../charts/BoxShareChart";
import { Section } from "../../components/bits";
import { Segmented } from "../../components/controls";
import { DataTable, type Column } from "../../components/DataTable";
import { Figure } from "../../components/Figure";
import type { GroupRow, TestA } from "../../data/types";
import { addDays } from "../../lib/dates";
import { formatDate, formatNumber, formatPercent, formatRate, symbolName } from "../../lib/format";
import { ExpiryTable } from "./ExpiryTable";
import { boxShareLegend } from "./legends";
import { OiFigure } from "./OiFigure";
import { PlaceboFigure } from "./PlaceboFigure";

const MODES = [
  { value: "weekly", label: "Each expiry" },
  { value: "monthly", label: "Monthly medians" },
] as const;

/** After the change, values above this level are called out in the note under the chart. */
const SPIKE_LEVEL = 0.25;

const GROUP_COLUMNS: readonly Column<GroupRow>[] = [
  { header: "Regime", cell: (row) => row.regime_label, wide: true },
  { header: "Index", cell: (row) => symbolName(row.symbol) },
  { header: "Expiries", cell: (row) => String(row.n), numeric: true },
  { header: "Mean share", cell: (row) => formatNumber(row.mean_share), numeric: true },
  { header: "Median share", cell: (row) => formatNumber(row.median_share), numeric: true },
  { header: "Share positive", cell: (row) => formatPercent(row.share_positive), numeric: true },
  { header: "Mean box (pts)", cell: (row) => formatNumber(row.mean_box), numeric: true },
  { header: "Median box (pts)", cell: (row) => formatNumber(row.median_box), numeric: true },
];

function PooledRows({ testA }: { readonly testA: TestA }) {
  const { headline } = testA;
  return (
    <>
      <tr>
        <th scope="row" colSpan={2}>All before {formatDate(testA.event)}</th>
        <td className="num">{headline.n_pre}</td>
        <td className="num">{formatNumber(headline.mean_share_pre)}</td>
        <td className="num">{formatNumber(headline.median_share_pre)}</td>
        <td className="num">{formatPercent(headline.share_positive_pre)}</td>
        <td colSpan={2} />
      </tr>
      <tr>
        <th scope="row" colSpan={2}>All after</th>
        <td className="num">{headline.n_post}</td>
        <td className="num">{formatNumber(headline.mean_share_post)}</td>
        <td className="num">{formatNumber(headline.median_share_post)}</td>
        <td colSpan={3} />
      </tr>
    </>
  );
}

/** Test A: the 2019 change in the exercise-tax base. The main result. */
export function TestASection({ testA }: { readonly testA: TestA }) {
  const [mode, setMode] = useState<BoxShareMode>("weekly");
  const spikes = testA.expiries.filter((row) => row.d >= testA.event && row.share > SPIKE_LEVEL);
  return (
    <Section
      id="test-a" eyebrow="Test A · the main result" title="The exercise tax and the box spread, 2017 to 2021"
      lead={<>
        Until {formatDate(addDays(testA.event, -1))} exercising an option cost {formatRate(testA.old_rate)} of the full
        contract value. A box (an in-the-money call at K<sub>1</sub> plus an in-the-money put at K<sub>2</sub>) pays
        exactly K<sub>2</sub> − K<sub>1</sub> at expiry, so its two holders together faced two tax charges. The chart
        shows how much of those two charges the closing price gave up.
      </>}
    >
      <Figure
        title="Box discount as a share of two tax charges"
        subtitle="One mark per index and expiry. 1.0 would mean both charges fully priced in; 0 means the box closed at its payoff."
        legend={boxShareLegend(mode)}
        controls={<Segmented legend="Show" hideLegend value={mode} choices={MODES} onChange={setMode} />}
        table={<ExpiryTable testA={testA} />}
        note={<>
          The denominator is two charges at the old rate on both sides of the change, so the scale does not move.
          After the change {spikes.length} of {testA.headline.n_post} values are above {SPIKE_LEVEL}, the first on{" "}
          {formatDate(spikes[0]?.d ?? testA.event)}; they pull the mean up to{" "}
          {formatNumber(testA.headline.mean_share_post)}, which is why the median is the summary used here.
        </>}
      >
        <BoxShareChart testA={testA} mode={mode} />
      </Figure>

      <div>
        <h3 className="sub-heading">By regime and index</h3>
        <DataTable
          caption="Box discount by tax regime and index. Share = discount divided by two tax charges at the old rate."
          columns={GROUP_COLUMNS} rows={testA.groups}
          rowKey={(row) => `${row.regime}-${row.symbol}`}
          footer={<PooledRows testA={testA} />}
        />
      </div>

      <PlaceboFigure placebo={testA.placebo} event={testA.event} />
      <OiFigure testA={testA} />
    </Section>
  );
}
