import type { Requirement } from '@/api/types';
import styles from './Requirements.module.css';

/** What has to work before a project counts as finished. */
export function Requirements({ items }: { items: Requirement[] }) {
  return (
    <ol className={styles.list}>
      {items.map(({ id, text }) => (
        <li key={id}>{text}</li>
      ))}
    </ol>
  );
}
