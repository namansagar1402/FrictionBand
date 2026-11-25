import { useId, type ReactNode } from "react";

export interface Choice<Value extends string> {
  readonly value: Value;
  readonly label: string;
  readonly disabled?: boolean;
}

type SegmentedProps<Value extends string> = {
  legend: string;
  value: Value;
  choices: readonly Choice<Value>[];
  onChange: (value: Value) => void;
  /** Hide the legend visually when a heading right above already names the control. */
  hideLegend?: boolean;
};

/** A radio group drawn as one segmented control. Keyboard and screen-reader behaviour is the browser's own. */
export function Segmented<Value extends string>({ legend, value, choices, onChange, hideLegend = false }: SegmentedProps<Value>) {
  const name = useId();
  return (
    <fieldset className="segmented">
      <legend className={hideLegend ? "visually-hidden" : undefined}>{legend}</legend>
      <div className="segmented-track">
        {choices.map((choice) => (
          <label key={choice.value} className="segmented-option">
            <input
              type="radio" name={name} value={choice.value} checked={choice.value === value}
              disabled={choice.disabled} onChange={() => onChange(choice.value)}
            />
            <span>{choice.label}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

type FieldProps = {
  label: string;
  hint?: string;
  children: (id: string, hintId: string | undefined) => ReactNode;
};

/** Label + control + optional hint, wired together with ids. */
export function Field({ label, hint, children }: FieldProps) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children(id, hintId)}
      {hint && <p id={hintId} className="field-hint">{hint}</p>}
    </div>
  );
}

type NumberFieldProps = {
  label: string;
  hint?: string;
  value: string;
  onChange: (value: string) => void;
  prefix?: string;
  step?: string;
};

/** Free-typed non-negative number. The raw text is kept so half-typed values are not rewritten. */
export function NumberField({ label, hint, value, onChange, prefix, step = "any" }: NumberFieldProps) {
  return (
    <Field label={label} hint={hint}>
      {(id, hintId) => (
        <div className="input-wrap">
          {prefix && <span className="input-prefix" aria-hidden="true">{prefix}</span>}
          <input
            id={id} className="input num" type="number" inputMode="decimal" min="0" step={step}
            value={value} aria-describedby={hintId} onChange={(event) => onChange(event.target.value)}
          />
        </div>
      )}
    </Field>
  );
}
