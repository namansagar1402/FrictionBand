import { JumpList, Section } from "../components/bits";
import { useSiteData } from "../data/DataContext";
import { formatDate } from "../lib/format";
import { Procedure } from "./methods/Procedure";
import { RegimeTable } from "./methods/RegimeTable";
import { Statistics } from "./methods/Statistics";

const JUMPS = [
  { id: "box", label: "Box discount" }, { id: "open-interest", label: "Open interest" },
  { id: "gap", label: "Futures gap" }, { id: "data", label: "Data and filters" },
  { id: "placebo", label: "Placebo procedure" }, { id: "limits", label: "Limits" },
  { id: "regimes", label: "Regime table" }, { id: "notice", label: "Notices" },
] as const;

export function Methods() {
  const { testA, testB, regimes, meta } = useSiteData();
  return (
    <>
      <header className="page-head">
        <p className="eyebrow">Methods</p>
        <h1>How the numbers are made, and where they stop</h1>
        <p className="lead">
          Both tests use relations that hold without a pricing model, computed from the exchange&rsquo;s daily
          closing files. This page defines each statistic, lists the filters, and says plainly what is not shown.
        </p>
        <JumpList jumps={JUMPS} />
      </header>

      <Statistics testA={testA} testB={testB} />
      <Procedure testA={testA} meta={meta} />
      <RegimeTable regimes={regimes} />

      <Section id="notice" eyebrow="Notices" title="Compliance notice and disclosure">
        <div className="notice-block">
          <p><strong>{meta.notice}</strong></p>
          <p>
            Nothing on this site is a recommendation to buy, sell, hold or exercise any security or derivative. The
            cost calculator is a research aid built from a table that includes secondary and unverified rows; it is
            not a tax, legal or accounting reference, and a contract note is the only authority on what a trade paid.
          </p>
          <p>Data source: {meta.source}. Data files generated on {formatDate(meta.generated)}.</p>
          <p className="disclosure">
            <strong>AI-assistance disclosure.</strong> The code and wording of this website were produced with an AI
            coding assistant (Claude, by Anthropic) under the author&rsquo;s direction. The author is responsible for
            the analysis, the data and every claim made here.
          </p>
        </div>
      </Section>
    </>
  );
}
