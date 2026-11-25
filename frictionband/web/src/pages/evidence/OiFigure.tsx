import { OiBarsChart, retained } from "../../charts/OiBarsChart";
import { DataTable, type Column } from "../../components/DataTable";
import { Figure } from "../../components/Figure";
import type { GroupRow, TestA } from "../../data/types";
import { formatPercent, symbolName } from "../../lib/format";
import { pooledInterestByRegime, type PooledInterest } from "../../lib/stats";
import { OI_LEGEND } from "./legends";

const AXIS_STEP = 0.5;

function percentOrDash(value: number | null): string {
  return value === null || Number.isNaN(value) ? "n/a" : formatPercent(value, 1);
}

const GROUP_COLUMNS: readonly Column<GroupRow>[] = [
  { header: "Regime", cell: (row) => row.regime_label, wide: true },
  { header: "Index", cell: (row) => symbolName(row.symbol) },
  { header: "Expiries", cell: (row) => String(row.n), numeric: true },
  { header: "In the money", cell: (row) => percentOrDash(row.oi_itm_mean), numeric: true },
  { header: "Out of the money", cell: (row) => percentOrDash(row.oi_otm_mean), numeric: true },
];

/** Second outcome: open interest left at the expiry close. It uses no prices at all. */
export function OiFigure({ testA }: { readonly testA: TestA }) {
  const pooled = pooledInterestByRegime(testA.expiries);
  const pooledColumns: readonly Column<PooledInterest>[] = [
    { header: "Regime, both indices pooled", wide: true, cell: (row) => testA.regime_labels[String(row.regime) as "1" | "2" | "3"] },
    { header: "Expiries", cell: (row) => String(row.n), numeric: true },
    { header: "In the money", cell: (row) => percentOrDash(row.itm), numeric: true },
    { header: "Out of the money", cell: (row) => percentOrDash(row.otm), numeric: true },
  ];
  const values = testA.groups.flatMap((group) => [retained(group, "itm"), retained(group, "otm")])
    .filter((value): value is number => value !== null);
  // One shared axis for both panels, so bar heights compare across them.
  const yMax = Math.ceil((Math.max(...values) * 1.12) / AXIS_STEP) * AXIS_STEP;
  const [noOptOut, optOut, intrinsic] = pooled;
  const before = [noOptOut?.itm ?? Number.NaN, optOut?.itm ?? Number.NaN];

  return (
    <Figure
      title="Open interest left at the expiry close, as a share of the previous day's"
      subtitle="A second outcome that uses no prices. Above 100% means open interest grew on expiry day."
      legend={OI_LEGEND}
      table={<>
        <DataTable caption="Open interest retained, by regime and index." columns={GROUP_COLUMNS} rows={testA.groups} rowKey={(row) => `${row.regime}-${row.symbol}`} />
        <DataTable caption="Open interest retained, both indices pooled." columns={pooledColumns} rows={pooled} rowKey={(row) => String(row.regime)} />
      </>}
      note={<>
        Pooled across both indices, in-the-money strikes kept {percentOrDash(Math.min(...before))} to{" "}
        {percentOrDash(Math.max(...before))} of the previous day&rsquo;s open interest while exercise was taxed
        on contract value, and {percentOrDash(intrinsic?.itm ?? null)} after. That is what holders closing out
        before the bell to avoid a taxed exercise would produce. Out-of-the-money strikes, which are never
        exercised, did not change ({percentOrDash(optOut?.otm ?? null)} against {percentOrDash(intrinsic?.otm ?? null)}).
      </>}
    >
      <div className="chart-pair">
        <div>
          <h4 className="chart-pair-title">In-the-money strikes</h4>
          <OiBarsChart groups={testA.groups} moneyness="itm" yMax={yMax} />
        </div>
        <div>
          <h4 className="chart-pair-title">Out-of-the-money strikes</h4>
          <OiBarsChart groups={testA.groups} moneyness="otm" yMax={yMax} />
        </div>
      </div>
    </Figure>
  );
}
