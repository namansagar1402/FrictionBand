import { JumpList } from "../components/bits";
import { useSiteData } from "../data/DataContext";
import { formatDate } from "../lib/format";
import { TestASection } from "./evidence/TestASection";
import { TestBSection } from "./evidence/TestBSection";

const JUMPS = [
  { id: "test-a", label: "Test A: exercise tax, 2019" },
  { id: "test-b", label: "Test B: futures tax, 2026 (suggestive)" },
] as const;

export function Evidence() {
  const { testA, testB, regimes, meta } = useSiteData();
  return (
    <>
      <header className="page-head">
        <p className="eyebrow">Evidence</p>
        <h1>Two rule changes, two tests</h1>
        <p className="lead">
          Test A is the result: {meta.test_a.index_expiries} index-expiries from {formatDate(meta.test_a.from)} to{" "}
          {formatDate(meta.test_a.to)}. Test B is a second look at a different tax, on {meta.test_b.days} days around{" "}
          {formatDate(testB.event)}, and is suggestive only.
        </p>
        <JumpList jumps={JUMPS} />
      </header>
      <TestASection testA={testA} />
      <TestBSection testB={testB} regimes={regimes} />
    </>
  );
}
