import { useState } from "react";
import { Field, NumberField, Segmented, type Choice } from "../../components/controls";
import { StatCard, StatGrid } from "../../components/Stat";
import type { Regimes } from "../../data/types";
import { exerciseOrSell, type ExerciseChoice, type OptionType } from "../../lib/costs";
import { formatDate, formatRate, formatRupees } from "../../lib/format";
import { toNumber } from "./form";

interface TrapForm {
  readonly date: string;
  readonly settlement: string;
  readonly strike: string;
  readonly optionType: OptionType;
}

const CONTRACT = { settlement: "27305", strike: "27300", optionType: "call" } as const;
const PRESETS: readonly { label: string; form: TrapForm }[] = [
  { label: "29 Aug 2019, Bank Nifty 27,305, 27,300 call", form: { date: "2019-08-29", ...CONTRACT } },
  { label: "5 Sep 2019, Bank Nifty 27,305, 27,300 call", form: { date: "2019-09-05", ...CONTRACT } },
];
const OPTION_TYPES: readonly Choice<OptionType>[] = [{ value: "call", label: "Call" }, { value: "put", label: "Put" }];

type Outcome = { ok: true; choice: ExerciseChoice } | { ok: false; message: string };

function evaluate(regimes: Regimes, form: TrapForm): Outcome {
  try {
    const choice = exerciseOrSell(regimes, {
      date: form.date, settlement: toNumber(form.settlement), strike: toNumber(form.strike), optionType: form.optionType,
    });
    return { ok: true, choice };
  } catch (cause) {
    if (cause instanceof RangeError) return { ok: false, message: cause.message };
    throw cause;
  }
}

function Verdict({ choice }: { readonly choice: ExerciseChoice }) {
  const base = choice.base === "settlement" ? "the full index level" : "intrinsic value";
  if (choice.intrinsic === 0) {
    return <p className="callout">Out of the money: the option is not exercised and no exercise tax arises.</p>;
  }
  if (choice.taxExceedsIntrinsic) {
    return (
      <p className="callout callout-warning" role="alert">
        <strong><span aria-hidden="true">⚠ </span>The tax is larger than the option is worth.</strong>{" "}
        Exercising pays {formatRupees(choice.taxIfExercised)} of tax per unit to collect{" "}
        {formatRupees(choice.intrinsic)}: a loss of {formatRupees(-choice.netIfExercised)} per unit. A holder was
        better off selling before the close, even below intrinsic value. That pressure is the box discount.
      </p>
    );
  }
  return (
    <p className="callout">
      The tax is charged on {base}, so it stays a small fraction of what the option pays. No trap.
    </p>
  );
}

/** Replays the pre-2019 choice facing the holder of a barely in-the-money option at expiry. */
export function ExerciseTrap({ regimes }: { readonly regimes: Regimes }) {
  const [form, setForm] = useState<TrapForm>(PRESETS[0]?.form ?? { date: regimes.coverage_from, ...CONTRACT });
  const patch = (change: Partial<TrapForm>): void => setForm((current) => ({ ...current, ...change }));
  const outcome = evaluate(regimes, form);

  return (
    <div className="trap">
      <div className="preset-row" role="group" aria-label="Presets">
        {PRESETS.map((preset) => (
          <button
            key={preset.label} type="button" className="button"
            aria-pressed={preset.form.date === form.date && preset.form.settlement === form.settlement && preset.form.strike === form.strike && preset.form.optionType === form.optionType}
            onClick={() => setForm(preset.form)}
          >
            {preset.label}
          </button>
        ))}
      </div>
      <form className="form-panel form-panel-wide card" onSubmit={(event) => event.preventDefault()} aria-label="Expiring option">
        <Field label="Expiry date">
          {(id) => (
            <input id={id} className="input num" type="date" min={regimes.coverage_from} value={form.date} onChange={(event) => patch({ date: event.target.value })} />
          )}
        </Field>
        <NumberField label="Index level at settlement" value={form.settlement} onChange={(settlement) => patch({ settlement })} />
        <NumberField label="Strike" value={form.strike} onChange={(strike) => patch({ strike })} />
        <Segmented legend="Option type" value={form.optionType} choices={OPTION_TYPES} onChange={(optionType) => patch({ optionType })} />
      </form>

      {outcome.ok ? (
        <div className="trap-result">
          <StatGrid>
            <StatCard label="Intrinsic value" value={formatRupees(outcome.choice.intrinsic)} />
            <StatCard
              label="Tax if exercised" value={formatRupees(outcome.choice.taxIfExercised)}
              detail={`${formatRate(outcome.choice.rate)} of ${outcome.choice.base === "settlement" ? "index level" : "intrinsic"}`}
            />
            <StatCard emphasis label="Kept after tax" value={formatRupees(outcome.choice.netIfExercised)} />
            <StatCard label="Tax if sold at intrinsic value instead" value={formatRupees(outcome.choice.taxIfSoldAtIntrinsic)} />
          </StatGrid>
          <Verdict choice={outcome.choice} />
          <p className="field-hint">Per unit of the index, on {formatDate(form.date)}. Taxes only; brokerage and other charges are left out.</p>
        </div>
      ) : (
        <p className="callout callout-warning" role="alert">{outcome.message}</p>
      )}
    </div>
  );
}
