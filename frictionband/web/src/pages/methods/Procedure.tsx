import { Section } from "../../components/bits";
import { FactList, Panel } from "../../components/PageHeader";
import type { Meta, TestA } from "../../data/types";
import { formatDate } from "../../lib/format";

type Props = { testA: TestA; meta: Meta };

function DataSection({ meta }: { readonly meta: Meta }) {
  return (
    <Section id="data" eyebrow="Data" title="Source and filters">
      <div className="split">
        <p>
          Source: {meta.source}. Test A reads the expiry day and the trading day before it for every weekly and
          monthly expiry from {formatDate(meta.test_a.from)} to {formatDate(meta.test_a.to)}:{" "}
          {meta.test_a.index_expiries} index-expiries of Nifty and Bank Nifty options. Test B reads {meta.test_b.days}{" "}
          days between {formatDate(meta.test_b.from)} and {formatDate(meta.test_b.to)}. Only derived statistics are
          published here; no raw exchange data is redistributed.
        </p>
        <Panel id="data-coverage" level={3} title="Coverage" note={`Files generated ${formatDate(meta.generated)}`}>
          <FactList
            facts={[
              { label: "Test A", value: <span className="num">{meta.test_a.index_expiries} index-expiries, {formatDate(meta.test_a.from)} to {formatDate(meta.test_a.to)}</span> },
              { label: "Test B", value: <span className="num">{meta.test_b.days} days, {formatDate(meta.test_b.from)} to {formatDate(meta.test_b.to)}</span> },
            ]}
          />
        </Panel>
      </div>
      <div className="split is-even">
        <div className="filter-card card">
          <h3>Test A filters</h3>
          <ul className="plain-list">
            <li>Index options that expire on the day measured.</li>
            <li>Box legs in the money by at least three old tax charges and at most 2.5% of the index.</li>
            <li>At least 100 contracts traded that day, and a closing price above zero.</li>
            <li>Open-interest strikes from one old tax charge to 2.5% of the index, in or out of the money.</li>
            <li>An expiry is kept only if it has at least one qualifying call and one qualifying put.</li>
          </ul>
        </div>
        <div className="filter-card card">
          <h3>Test B filters</h3>
          <ul className="plain-list">
            <li>Nifty options that share their expiry with the nearest future 8 to 45 days from expiry.</li>
            <li>Strikes within 1% of the futures close.</li>
            <li>At least 500 lots traded in both the call and the put.</li>
            <li>At least three such strikes on the day.</li>
            <li>The days between the two periods shown on the chart are not in the sample.</li>
          </ul>
        </div>
      </div>
    </Section>
  );
}

function PlaceboSection({ testA }: { readonly testA: TestA }) {
  const { placebo } = testA;
  const box = placebo.box_share;
  const span = 2 * placebo.window;
  return (
    <Section
      id="placebo" eyebrow="Inference" title="The placebo-date procedure"
      lead="With one event date, ordinary standard errors say little. The test asks instead: if the break date were moved to every other possible date, how often would the shift look this large?"
    >
      <div className="split">
        <div className="prose">
          <ol className="step-list">
            <li>Reduce each outcome to one value per expiry date: the mean across the indices expiring that day.</li>
            <li>
              For a candidate break, take the mean of the {placebo.window} expiry dates before it minus the mean of
              the {placebo.window} from it onward. At {formatDate(testA.event)} this is the real shift.
            </li>
            <li>
              Repeat at every candidate whose two windows lie wholly on one side of {formatDate(testA.event)}, so that
              no placebo window contains the real change. That leaves {box.n_placebos} placebo dates.
            </li>
            <li>
              p = (1 + the number of placebo shifts at least as large in size as the real one) ÷ (1 + the number of
              placebo dates). With none as large, p = 1 ÷ {box.n_placebos + 1} = {box.p_value}.
            </li>
          </ol>
          <p>
            Neighbouring placebo windows share most of their expiries. Counting windows of {span} expiry dates that do
            not overlap at all gives {box.independent_windows}; that, not {box.n_placebos},
            is the number of independent comparisons.
          </p>
        </div>
        <Panel id="placebo-facts" level={3} title="The test in numbers" note="Box discount share">
          <FactList
            facts={[
              { label: "Window", value: <span className="num">{placebo.window} expiry dates on each side</span> },
              { label: "Placebo dates", value: <span className="num">{box.n_placebos}</span> },
              { label: "Not overlapping", value: <span className="num">{box.independent_windows} windows of {span} expiry dates</span> },
              { label: "Smallest p", value: <span className="num">1 ÷ {box.n_placebos + 1} = {box.p_value}</span> },
            ]}
          />
        </Panel>
      </div>
    </Section>
  );
}

/** Where the numbers come from, which rows are kept, how the placebo test works, and what is not shown. */
export function Procedure({ testA, meta }: Props) {
  return (
    <>
      <DataSection meta={meta} />
      <PlaceboSection testA={testA} />

      <Section id="limits" eyebrow="Limits" title="What these results do not establish">
        <ul className="limit-grid">
          <li>
            <strong>Closing prices are last-half-hour averages, not synchronous quotes.</strong> The legs of a box
            or of a synthetic forward were not necessarily tradeable together at the prices used.
          </li>
          <li>
            <strong>&ldquo;About half the tax&rdquo; is an average the data do not yet explain.</strong> Nothing
            here says why the discount settled near one charge rather than two, or near none.
          </li>
          <li>
            <strong>Whether a long future held to expiry pays the tax at settlement is unconfirmed.</strong> Test B
            draws both readings because that point decides which bound applies.
          </li>
          <li>Six non-overlapping windows is a small number, and expiries close in time are not independent.</li>
          <li>Test B has one event, a short sample and no placebo test. It is suggestive only.</li>
          <li>Several rows of the cost table are flagged secondary or unverified; see the table below.</li>
        </ul>
      </Section>
    </>
  );
}
