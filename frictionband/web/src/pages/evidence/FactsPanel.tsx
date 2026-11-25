import { jumpTo } from "../../components/bits";
import { FactList, Panel, type Fact } from "../../components/PageHeader";
import type { Meta, TestA, TestB } from "../../data/types";
import { formatDate } from "../../lib/format";

type TestFactsProps = { id: string; name: string; standing: string; facts: readonly Fact[] };

function TestFacts({ id, name, standing, facts }: TestFactsProps) {
  return (
    <div className="fact-group">
      <div className="fact-group-head">
        <h3 className="fact-group-title">{name} <span className="fact-group-standing">{standing}</span></h3>
        <button type="button" className="jump-button" onClick={() => jumpTo(id)}>
          Jump to {name} <span aria-hidden="true">↓</span>
        </button>
      </div>
      <FactList facts={facts} />
    </div>
  );
}

type Props = { testA: TestA; testB: TestB; meta: Meta };

/** The header panel of the evidence page: what each test rests on, read from the data files. */
export function FactsPanel({ testA, testB, meta }: Props) {
  const { headline } = testA;
  const { pre, post } = testB.quantiles;
  return (
    <Panel id="evidence-facts" title="The samples" note="Daily closing files, NSE">
      <TestFacts
        id="test-a" name="Test A" standing="the main result"
        facts={[
          { label: "Sample", value: <><strong className="num">{meta.test_a.index_expiries}</strong> index-expiries: {headline.n_pre} before, {headline.n_post} after</> },
          { label: "Dates", value: <span className="num">{formatDate(meta.test_a.from)} to {formatDate(meta.test_a.to)}</span> },
          { label: "Event", value: <><span className="num">{formatDate(testA.event)}</span>: exercise tax moves to intrinsic value</> },
        ]}
      />
      <TestFacts
        id="test-b" name="Test B" standing="suggestive only"
        facts={[
          { label: "Sample", value: <><strong className="num">{meta.test_b.days}</strong> trading days: {pre.n} before, {post.n} after</> },
          { label: "Dates", value: <span className="num">{formatDate(meta.test_b.from)} to {formatDate(meta.test_b.to)}</span> },
          { label: "Event", value: <><span className="num">{formatDate(testB.event)}</span>: tax on selling a future rises</> },
        ]}
      />
    </Panel>
  );
}
