import { useId, type ComponentProps, type ReactNode } from 'react';

interface Extra {
  label: string;
  hint?: ReactNode;
}

export function Field({ label, hint, ...input }: Extra & ComponentProps<'input'>) {
  const hintId = useId();
  return (
    <label className="field">
      <span>{label}</span>
      {hint && (
        <span id={hintId} className="soft small">
          {hint}
        </span>
      )}
      <input className="input" aria-describedby={hint ? hintId : undefined} {...input} />
    </label>
  );
}

export function TextArea({ label, hint, ...input }: Extra & ComponentProps<'textarea'>) {
  const hintId = useId();
  return (
    <label className="field">
      <span>{label}</span>
      {hint && (
        <span id={hintId} className="soft small">
          {hint}
        </span>
      )}
      <textarea className="input" aria-describedby={hint ? hintId : undefined} {...input} />
    </label>
  );
}

export function Select({
  label,
  hint,
  empty,
  options,
  ...select
}: Extra & {
  empty?: string;
  options: readonly (string | { value: string; label: string })[];
} & ComponentProps<'select'>) {
  const hintId = useId();
  return (
    <label className="field">
      <span>{label}</span>
      {hint && (
        <span id={hintId} className="soft small">
          {hint}
        </span>
      )}
      <select className="input" aria-describedby={hint ? hintId : undefined} {...select}>
        {empty !== undefined && <option value="">{empty}</option>}
        {options.map((option) => {
          const { value, label: text } =
            typeof option === 'string' ? { value: option, label: option } : option;
          return (
            <option key={value} value={value}>
              {text}
            </option>
          );
        })}
      </select>
    </label>
  );
}
