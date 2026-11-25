import { useMemo, useState } from "react";
import { Section } from "../components/bits";
import { useSiteData } from "../data/DataContext";
import { addDays, todayIso } from "../lib/dates";
import { formatDate } from "../lib/format";
import { BreakdownTable, RegimeRowsInForce } from "./costs/Breakdown";
import { CalculatorForm } from "./costs/CalculatorForm";
import { ComparePanel } from "./costs/ComparePanel";
import { ExerciseTrap } from "./costs/ExerciseTrap";
import { defaultForm, evaluate, type CalcForm } from "./costs/form";

export function Costs() {
  const { regimes } = useSiteData();
  const [form, setForm] = useState<CalcForm>(() => {
    const today = todayIso();
    return defaultForm(today < regimes.coverage_from ? regimes.coverage_from : today);
  });
  const result = useMemo(() => evaluate(regimes, form), [regimes, form]);
  const intrinsicFrom =
    regimes.stt.find((entry) => entry.option_exercise_base === "intrinsic")?.effective_from ?? regimes.coverage_from;

  const update = (patch: Partial<CalcForm>): void => {
    setForm((current) => {
      const next = { ...current, ...patch };
      // A future cannot be exercised: fall back to the taxed side rather than keep an impossible order.
      return next.instrument === "future" && next.side === "exercise" ? { ...next, side: "sell" } : next;
    });
  };

  return (
    <>
      <header className="page-head">
        <p className="eyebrow">Costs</p>
        <h1>What the statute charges, and to whom</h1>
        <p className="lead">
          Every number on this page comes from the regime table ({regimes.market}, from{" "}
          {formatDate(regimes.coverage_from)}). Each row carries its source and a flag saying how well it is sourced.
          Check a contract note before relying on any of it.
        </p>
      </header>

      <Section id="calculator" eyebrow="Calculator" title="Statutory cost of one order">
        <div className="calc-layout">
          <CalculatorForm form={form} coverageFrom={regimes.coverage_from} onChange={update} />
          <div className="calc-output">
            {result.ok ? (
              <BreakdownTable breakdown={result.breakdown} />
            ) : (
              <p className="callout callout-warning" role="alert">{result.message}</p>
            )}
          </div>
        </div>
      </Section>

      {result.ok && (
        <>
          <Section id="in-force" eyebrow="Provenance" title="Regime rows in force on this date">
            <RegimeRowsInForce breakdown={result.breakdown} />
          </Section>
          <Section id="compare" eyebrow="Compare" title="Compare with the previous regime">
            <ComparePanel comparison={result.comparison} date={form.date} />
          </Section>
        </>
      )}

      <Section
        id="trap" eyebrow="Exercise or sell?" title="The exercise trap before September 2019"
        lead={`Until ${formatDate(addDays(intrinsicFrom, -1))} the tax on exercise was charged on the whole contract value, not on what the option paid. For an option only just in the money, the tax could be several times the payoff.`}
      >
        <ExerciseTrap regimes={regimes} />
      </Section>
    </>
  );
}
