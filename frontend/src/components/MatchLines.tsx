import type { ReactNode } from 'react';
import styles from './MatchLines.module.css';

export interface MatchLine {
  key: string;
  isMet: boolean;
  /** Nice to have. When it isn’t met it stays grey, because nothing is wrong. */
  isOptional?: boolean;
  text: string;
  note: ReactNode;
}

/** What a role needs, line by line: green for what somebody has, red for what is missing, grey for what doesn’t matter much. */
export function MatchLines({ lines }: { lines: MatchLine[] }) {
  return (
    <ul className={styles.lines}>
      {lines.map(({ key, isMet, isOptional, text, note }) => (
        <li key={key} className={isMet ? styles.met : isOptional ? styles.neutral : styles.missing}>
          <span aria-hidden>{isMet ? '✓' : isOptional ? '–' : '✕'}</span>
          <span>
            <span className="visually-hidden">{isMet ? 'Yes: ' : 'No: '}</span>
            {text}
          </span>
          <span className={styles.note}>{note}</span>
        </li>
      ))}
    </ul>
  );
}
