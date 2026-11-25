import { Link } from "react-router-dom";
import { Panel } from "../../components/PageHeader";
import type { TestA } from "../../data/types";
import { formatDate, formatNumber } from "../../lib/format";

type BarProps = {
  side: "Before" | "After";
  tone: "ochre" | "indigo";
  value: number;
  note: string;
};

/** One side of the comparison. The track runs from 0 to 1.0, the level at which both tax charges are priced in. */
function ResultBar({ side, tone, value, note }: BarProps) {
  const fill = `${Math.min(Math.max(value, 0), 1) * 100}%`;
  return (
    <li className={`result-bar tone-${tone}`}>
      <p className="result-bar-head">
        <span className="result-bar-side">{side}</span>
        <span className="result-bar-value num">{formatNumber(value)}</span>
      </p>
      <div className="result-bar-track" aria-hidden="true">
        <span className="result-bar-fill" style={{ width: fill }} />
      </div>
      <p className="result-bar-note">{note}</p>
    </li>
  );
}

/** The header panel of the overview: the main result as a before/after pair, built from test_a.json. */
export function KeyResult({ testA }: { readonly testA: TestA }) {
  const { headline } = testA;
  return (
    <Panel id="key-result" title="Key result" note={`Rule change on ${formatDate(testA.event)}`}>
      <p className="result-claim">Box discount as a share of two tax charges</p>
      <ol className="result-bars">
        <ResultBar
          side="Before" tone="ochre" value={headline.mean_share_pre}
          note={`Mean of ${headline.n_pre} expiries, exercise taxed on full contract value`}
        />
        <ResultBar
          side="After" tone="indigo" value={headline.median_share_post}
          note={`Median of ${headline.n_post} expiries, exercise taxed on intrinsic value only`}
        />
      </ol>
      <p className="result-scale" aria-hidden="true">
        <span className="num">0</span>
        <span className="num">0.5</span>
        <span className="num">1.0</span>
      </p>
      <p className="result-foot">
        <span>1.0 would mean both charges fully priced in.</span>
        <Link to="/evidence" className="arrow-link">See the evidence</Link>
      </p>
    </Panel>
  );
}
