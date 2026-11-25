import { useId, type ReactNode } from "react";
import { Field, NumberField, Segmented, type Choice } from "../../components/controls";
import type { Instrument, OptionType, Side } from "../../lib/costs";
import { formatDate } from "../../lib/format";
import type { CalcForm } from "./form";

const INSTRUMENTS: readonly Choice<Instrument>[] = [
  { value: "option", label: "Index option" },
  { value: "future", label: "Index future" },
];

const OPTION_TYPES: readonly Choice<OptionType>[] = [
  { value: "call", label: "Call" },
  { value: "put", label: "Put" },
];

/** A named group of related fields inside the form panel. */
function FieldGroup({ title, children }: { readonly title: string; readonly children: ReactNode }) {
  const id = useId();
  return (
    <div className="field-group" role="group" aria-labelledby={id}>
      <p id={id} className="field-group-title">{title}</p>
      {children}
    </div>
  );
}

type Props = {
  form: CalcForm;
  coverageFrom: string;
  onChange: (patch: Partial<CalcForm>) => void;
};

/** Inputs of the statutory cost calculator. Holds no state of its own. */
export function CalculatorForm({ form, coverageFrom, onChange }: Props) {
  const sides: readonly Choice<Side>[] = [
    { value: "buy", label: "Buy" },
    { value: "sell", label: "Sell" },
    { value: "exercise", label: "Exercise", disabled: form.instrument === "future" },
  ];
  const exercising = form.side === "exercise";
  const priceLabel = form.instrument === "option" ? "Premium per unit" : "Futures price";

  return (
    <form className="form-panel card" onSubmit={(event) => event.preventDefault()} aria-label="Order details">
      <FieldGroup title="Order">
        <Field label="Trade date" hint={`Any date from ${formatDate(coverageFrom)}, where the regime table begins.`}>
          {(id, hintId) => (
            <input
              id={id} className="input num" type="date" min={coverageFrom} value={form.date}
              aria-describedby={hintId} onChange={(event) => onChange({ date: event.target.value })}
            />
          )}
        </Field>
        <Segmented
          legend="Instrument" value={form.instrument} choices={INSTRUMENTS}
          onChange={(instrument) => onChange({ instrument })}
        />
        <Segmented legend="Side" value={form.side} choices={sides} onChange={(side) => onChange({ side })} />
      </FieldGroup>

      <FieldGroup title={exercising ? "Exercise" : "Price"}>
        {exercising ? (
          <>
            <NumberField
              label="Settlement price of the index" prefix="₹" value={form.settlement}
              onChange={(settlement) => onChange({ settlement })}
            />
            <NumberField label="Strike" prefix="₹" value={form.strike} onChange={(strike) => onChange({ strike })} />
            <Segmented
              legend="Option type" value={form.optionType} choices={OPTION_TYPES}
              onChange={(optionType) => onChange({ optionType })}
            />
          </>
        ) : (
          <NumberField label={priceLabel} prefix="₹" value={form.price} onChange={(price) => onChange({ price })} />
        )}
      </FieldGroup>

      <FieldGroup title="Size and brokerage">
        <div className="field-pair">
          <NumberField label="Lot size (units)" step="1" value={form.lotSize} onChange={(lotSize) => onChange({ lotSize })} />
          <NumberField label="Lots" step="1" value={form.lots} onChange={(lots) => onChange({ lots })} />
        </div>
        <NumberField
          label="Brokerage for the order" prefix="₹" value={form.brokerage}
          hint="Flat amount charged by the broker. GST applies to it."
          onChange={(brokerage) => onChange({ brokerage })}
        />
      </FieldGroup>
    </form>
  );
}
