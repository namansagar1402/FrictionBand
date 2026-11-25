import { PageHeader } from "../components/PageHeader";
import { useSiteData } from "../data/DataContext";
import { formatDate } from "../lib/format";
import { FactsPanel } from "./evidence/FactsPanel";
import { TestASection } from "./evidence/TestASection";
import { TestBSection } from "./evidence/TestBSection";

export function Evidence() {
  const { testA, testB, regimes, meta } = useSiteData();
  return (
    <>
      <PageHeader
        eyebrow="Evidence" title="Two rule changes, two tests"
        lede={<>
          Test A is the result: {meta.test_a.index_expiries} index-expiries from {formatDate(meta.test_a.from)} to{" "}
          {formatDate(meta.test_a.to)}. Test B is a second look at a different tax, on {meta.test_b.days} days around{" "}
          {formatDate(testB.event)}, and is suggestive only.
        </>}
        aside={<FactsPanel testA={testA} testB={testB} meta={meta} />}
      />
      <div className="container page-body">
        <TestASection testA={testA} />
        <TestBSection testB={testB} regimes={regimes} />
      </div>
    </>
  );
}
