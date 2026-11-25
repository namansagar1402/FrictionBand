import { Link } from "react-router-dom";
import { BoxShareChart } from "../charts/BoxShareChart";
import { Section } from "../components/bits";
import { Figure } from "../components/Figure";
import { PageHeader } from "../components/PageHeader";
import { StatCard, StatGrid } from "../components/Stat";
import { useSiteData } from "../data/DataContext";
import { regimeOn } from "../lib/costs";
import { addDays } from "../lib/dates";
import { formatDate, formatNumber, formatPercent, formatRate, formatSigned } from "../lib/format";
import { pooledInterestByRegime } from "../lib/stats";
import { ExpiryTable } from "./evidence/ExpiryTable";
import { boxShareLegend } from "./evidence/legends";
import { KeyResult } from "./overview/KeyResult";

const CARDS = [
  { to: "/evidence", kicker: "01", title: "Evidence", text: "Both tests in full: every expiry, the placebo dates, the open-interest outcome, and the 2026 futures test with its caveats." },
  { to: "/costs", kicker: "02", title: "Cost calculator", text: "What an order pays in statutory charges on any date since 2016, and the exercise trap that existed before September 2019." },
  { to: "/methods", kicker: "03", title: "Methods and limits", text: "The two statistics as formulas, the filters, the placebo procedure, what the data cannot show, and every source." },
] as const;

export function Overview() {
  const { testA, testB, regimes } = useSiteData();
  const { headline, placebo } = testA;
  const [noOptOut, optOut, intrinsic] = pooledInterestByRegime(testA.expiries);
  const lowBefore = Math.min(noOptOut?.itm ?? 0, optOut?.itm ?? 0);
  const highBefore = Math.max(noOptOut?.itm ?? 0, optOut?.itm ?? 0);
  const allPositive = headline.share_positive_pre === 1;
  const futuresBefore = regimeOn(regimes, addDays(testB.event, -1)).stt.futures_sale;
  const futuresAfter = regimeOn(regimes, testB.event).stt.futures_sale;

  return (
    <>
      <PageHeader
        statement eyebrow="B.Tech research project · NSE index derivatives"
        title={<>
          A tax that only one side of a trade pays should push a no-arbitrage price in one direction only,
          and the push should move on the day the rule changes.
        </>}
        lede={<>
          India&rsquo;s Securities Transaction Tax is side-specific. The option seller pays on premium, the option
          buyer pays when an in-the-money option is exercised, and only the seller of a future pays on notional.
          FrictionBand looks for the footprints in prices that need no pricing model.
        </>}
        aside={<KeyResult testA={testA} />}
      />

      <div className="container page-body">
        <Section
          id="headline" eyebrow={`Main result · ${formatDate(testA.event)}`}
          title="The discount was about half the tax, and it fell to almost nothing in a week"
          lead={<>
            Until {formatDate(addDays(testA.event, -1))} an exercised option paid {formatRate(testA.old_rate)} of the
            full contract value; from {formatDate(testA.event)}, the same rate on intrinsic value only. A box spread
            pays a fixed amount at expiry, so before the change it should close below that payoff by up to two tax charges.
          </>}
        >
          <StatGrid>
            <StatCard
              tone="ochre" label="Before the change: mean box discount" value={formatNumber(headline.mean_share_pre)}
              detail={`of two tax charges; ${headline.n_pre} expiries, ${allPositive ? "every one positive" : `${formatPercent(headline.share_positive_pre)} positive`}`}
            />
            <StatCard
              tone="indigo" label="After the change: median box discount" value={formatNumber(headline.median_share_post)}
              detail={`of two tax charges; ${headline.n_post} expiries`}
            />
            <StatCard
              label="Placebo-date test" value={`p = ${placebo.box_share.p_value}`}
              detail={`the real date ranks first among ${placebo.box_share.n_placebos} placebo break dates; only ${placebo.box_share.independent_windows} windows do not overlap`}
            />
            <StatCard
              label="In-the-money open interest left at the expiry close"
              value={<>{formatNumber(lowBefore * 100, 0)}–{formatPercent(highBefore)} <span className="stat-arrow">→</span> {formatPercent(intrinsic?.itm ?? 0)}</>}
              detail="before → after; out-of-the-money strikes did not change; this outcome uses no prices"
            />
          </StatGrid>

          <Figure
            title="Box discount as a share of two tax charges, each expiry"
            subtitle="1.0 would mean both tax charges fully priced in; 0 means no discount."
            legend={boxShareLegend("weekly")}
            table={<ExpiryTable testA={testA} />}
          >
            <BoxShareChart testA={testA} mode="weekly" compact />
          </Figure>
        </Section>

        <nav className="card-row" aria-label="Go further">
          {CARDS.map((card) => (
            <Link key={card.to} to={card.to} className="card-link card">
              <span className="card-kicker num">{card.kicker}</span>
              <span className="card-title">{card.title}</span>
              <span className="card-text">{card.text}</span>
              <span className="card-more">Open <span className="card-arrow" aria-hidden="true">→</span></span>
            </Link>
          ))}
        </nav>

        <div className="two-up">
          <Section id="second-test" eyebrow="Second test · suggestive only" title="The 2026 futures tax">
            <p>
              On {formatDate(testB.event)} the tax on selling a future rose from {formatRate(futuresBefore)} to{" "}
              {formatRate(futuresAfter)} of notional. The gap between the Nifty future and the option-implied forward
              sits below zero; its 20th percentile moved from{" "}
              <span className="num">{formatSigned(testB.quantiles.pre.p20, 1)}</span> to{" "}
              <span className="num">{formatSigned(testB.quantiles.post.p20, 1)}</span> points while its 80th
              percentile did not move. With {testB.quantiles.pre.n} days before, {testB.quantiles.post.n} after and
              one event, this is suggestive, not established.
            </p>
            <p><Link to="/evidence" className="arrow-link">Test B, with its caveats</Link></p>
          </Section>
          <Section id="limits" eyebrow="Read this too" title="What the data do not show">
            <ul className="plain-list">
              <li>Closing prices are last-half-hour averages, not synchronous quotes.</li>
              <li>&ldquo;About half the tax&rdquo; is an average that the data do not yet explain.</li>
              <li>Whether a long future held to expiry pays the tax at settlement is unconfirmed.</li>
            </ul>
            <p><Link to="/methods" className="arrow-link">Methods and limits in full</Link></p>
          </Section>
        </div>
      </div>
    </>
  );
}
