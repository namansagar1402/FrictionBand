import { Section } from "../components/bits";
import { PageHeader, Panel } from "../components/PageHeader";
import { ContentsList, TocSidebar, type ContentsItem, type TocItem } from "../components/Toc";
import { useSiteData } from "../data/DataContext";
import type { SiteData } from "../data/types";
import { SERIES_KEYS } from "../lib/costs";
import { formatDate } from "../lib/format";
import { Procedure } from "./methods/Procedure";
import { RegimeTable } from "./methods/RegimeTable";
import { Statistics } from "./methods/Statistics";

const SECTIONS: readonly TocItem[] = [
  { id: "box", label: "Box discount" }, { id: "open-interest", label: "Open interest" },
  { id: "gap", label: "Futures gap" }, { id: "data", label: "Data and filters" },
  { id: "placebo", label: "Placebo procedure" }, { id: "limits", label: "Limits" },
  { id: "regimes", label: "Regime table" }, { id: "notice", label: "Notices" },
];

/** The same sections as the sidebar, each with a fact from the data files saying what it holds. */
function contents({ testA, regimes, meta }: SiteData): readonly ContentsItem[] {
  const regimeRows = SERIES_KEYS.reduce((count, key) => count + regimes[key].length, 0);
  const notes: Readonly<Record<string, string>> = {
    box: "Test A", "open-interest": "Test A", gap: "Test B",
    data: `${meta.test_a.index_expiries} expiries, ${meta.test_b.days} days`,
    placebo: `${testA.placebo.box_share.n_placebos} placebo dates`,
    regimes: `${regimeRows} dated rows`,
  };
  return SECTIONS.map((section) => ({ ...section, note: notes[section.id] }));
}

export function Methods() {
  const data = useSiteData();
  const { testA, testB, regimes, meta } = data;
  return (
    <>
      <PageHeader
        eyebrow="Methods" title="How the numbers are made, and where they stop"
        lede={<>
          Both tests use relations that hold without a pricing model, computed from the exchange&rsquo;s daily
          closing files. This page defines each statistic, lists the filters, and says plainly what is not shown.
        </>}
        aside={
          <Panel id="methods-contents" title="On this page">
            <ContentsList items={contents(data)} />
          </Panel>
        }
      />

      <div className="container page-body methods-layout">
        <TocSidebar title="On this page" items={SECTIONS} />
        <div className="methods-content">
          <Statistics testA={testA} testB={testB} />
          <Procedure testA={testA} meta={meta} />
          <RegimeTable regimes={regimes} />

          <Section id="notice" eyebrow="Notices" title="Compliance notice and disclosure">
            <div className="notice-block card">
              <div>
                <p><strong>{meta.notice}</strong></p>
                <p>
                  Nothing on this site is a recommendation to buy, sell, hold or exercise any security or derivative. The
                  cost calculator is a research aid built from a table that includes secondary and unverified rows; it is
                  not a tax, legal or accounting reference, and a contract note is the only authority on what a trade paid.
                </p>
                <p>Data source: {meta.source}. Data files generated on {formatDate(meta.generated)}.</p>
              </div>
              <p className="disclosure">
                <strong>AI-assistance disclosure.</strong> The code and wording of this website were produced with an AI
                coding assistant (Claude, by Anthropic) under the author&rsquo;s direction. The author is responsible for
                the analysis, the data and every claim made here.
              </p>
            </div>
          </Section>
        </div>
      </div>
    </>
  );
}
