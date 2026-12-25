import type { ReactNode } from 'react';

interface Props<T> {
  legend: string;
  hint?: ReactNode;
  options: readonly { value: T; label: string }[];
  chosen: readonly T[];
  onChange: (chosen: T[]) => void;
  max?: number;
}

/** Pick any number of short choices. With `max={1}` a new choice replaces the old one. */
export function Chips<T extends string | number>({
  legend,
  hint,
  options,
  chosen,
  onChange,
  max,
}: Props<T>) {
  function toggle(value: T) {
    if (chosen.includes(value)) onChange(chosen.filter((other) => other !== value));
    else if (max === 1) onChange([value]);
    else if (!max || chosen.length < max) onChange([...chosen, value]);
  }

  return (
    <fieldset className="stack" style={{ gap: 10 }}>
      <legend style={{ padding: 0, fontWeight: 600, marginBottom: 6 }}>{legend}</legend>
      {hint && <p className="soft small">{hint}</p>}
      <div className="row">
        {options.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            className="chip"
            aria-pressed={chosen.includes(value)}
            onClick={() => toggle(value)}
          >
            {label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

export const asOptions = (words: readonly string[]) =>
  words.map((word) => ({ value: word, label: word }));
