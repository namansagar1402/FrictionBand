import type { ReactNode } from "react";
import { Section } from "../../components/bits";
import type { TestA, TestB } from "../../data/types";
import { formatNumber, formatRate } from "../../lib/format";

type FormulaProps = { name: string; label: string; children: ReactNode };

/** A displayed formula in plain HTML, with a short name above it. The aria-label reads it out in words. */
function Formula({ name, label, children }: FormulaProps) {
  return (
    <div className="formula">
      <p className="formula-name">{name}</p>
      <p className="formula-body" role="math" aria-label={label}>{children}</p>
    </div>
  );
}

type Props = { testA: TestA; testB: TestB };

/** The two statistics, each defined so that it could be recomputed from the exchange's daily files. */
export function Statistics({ testA, testB }: Props) {
  const rate = formatRate(testA.old_rate);
  return (
    <>
      <Section
        id="box" eyebrow="Statistic 1 · Test A" title="Box discount as a share of two tax charges"
        lead="A box is an in-the-money call at a low strike plus an in-the-money put at a high strike. At expiry it pays the difference between the strikes whatever the index does, so its price needs no model."
      >
        <div className="split is-even">
          <div className="formula-column">
            <div className="formula-block card">
              <Formula name="Discount, in index points" label="D equals K two bar minus K one bar, minus C bar plus P bar">
                <var>D</var> = (<var>K̄</var><sub>2</sub> − <var>K̄</var><sub>1</sub>) − (<var>C̄</var> + <var>P̄</var>)
              </Formula>
              <Formula name="Share of two tax charges" label="Share equals D divided by two times the old rate times S">
                share = <var>D</var> ÷ (2 × {rate} × <var>S</var>)
              </Formula>
            </div>
            <p>
              Why two charges is the ceiling: a holder would sell down to intrinsic value minus the tax, while a writer
              would buy back at intrinsic value. The closing price can settle anywhere between the two.
            </p>
          </div>
          <dl className="definitions">
            <div><dt><var>C̄</var>, <var>K̄</var><sub>1</sub></dt><dd>mean closing price and mean strike of the qualifying in-the-money calls on expiry day</dd></div>
            <div><dt><var>P̄</var>, <var>K̄</var><sub>2</sub></dt><dd>the same for the qualifying in-the-money puts</dd></div>
            <div><dt><var>D</var></dt><dd>the box discount in index points: how far the box closed below its payoff</dd></div>
            <div><dt><var>S</var></dt><dd>the index level at expiry: the expiring future&rsquo;s settlement price or, where the file has none, the median level implied by put-call parity at the five strikes where call and put prices are closest</dd></div>
            <div><dt>2 × {rate} × <var>S</var></dt><dd>two exercise-tax charges at the old rule, one for each leg. The same denominator is used after the change, so the scale is constant. A share of 1.0 would mean both charges fully priced in</dd></div>
          </dl>
        </div>
      </Section>

      <Section
        id="open-interest" eyebrow="Statistic 2 · Test A" title="Open interest retained at the expiry close"
        lead="If exercise is taxed on contract value, holders of in-the-money options have a reason to close out before the bell. This outcome counts contracts and uses no prices."
      >
        <div className="split is-even">
          <div className="formula-block card">
            <Formula name="Open interest retained" label="R equals the sum of open interest at the expiry close divided by the sum of open interest on the previous trading day">
              <var>R</var> = Σ OI<sub>expiry close</sub> ÷ Σ OI<sub>previous day</sub>
            </Formula>
            <Formula name="Log gap" label="Log gap equals the natural log of R in the money divided by R out of the money">
              log gap = ln(<var>R</var><sub>in the money</sub> ÷ <var>R</var><sub>out of the money</sub>)
            </Formula>
          </div>
          <p>
            The sums run over strikes between one old tax charge and 2.5% of the index in the money (or the same
            distance out of the money, as a control), counting only strikes that had open interest the day before.
            The log gap is the series used in the placebo test.
          </p>
        </div>
      </Section>

      <Section
        id="gap" eyebrow="Statistic 3 · Test B" title="Future minus option-implied forward"
        lead="A long call and a short put at one strike pay the same as a future. The gap between the two prices should stay inside a band set by the costs of trading each side."
      >
        <div className="split is-even">
          <div className="formula-block card">
            <Formula name="Futures minus synthetic forward" label="W equals F minus the quantity K plus e to the r T times C minus P">
              <var>W</var> = <var>F</var> − [<var>K</var> + e<sup><var>rT</var></sup> (<var>C</var> − <var>P</var>)]
            </Formula>
          </div>
          <p>
            <var>F</var> is the Nifty futures close, <var>C</var> and <var>P</var> the call and put closes at strike{" "}
            <var>K</var>, <var>T</var> the time to expiry in years and <var>r</var> ={" "}
            {formatNumber(testB.annual_rate * 100, 1)}% a year. The daily value is the median of <var>W</var> across
            strikes, scaled to Nifty {formatNumber(testB.reference_level, 0)}; the spread is the interquartile range
            across the same strikes. The statutory bounds are computed for an at-the-money, 30-day pair at that level
            from taxes and exchange charges only, with positions held to expiry.
          </p>
        </div>
      </Section>
    </>
  );
}
