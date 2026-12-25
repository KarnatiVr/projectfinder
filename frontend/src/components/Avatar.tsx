import { Link } from 'react-router';
import type { Person } from '@/api/types';
import { initials } from '@/lib/format';
import styles from './Avatar.module.css';

const COLOURS = 4;

export function Avatar({ person, isLarge = false }: { person: Person; isLarge?: boolean }) {
  // The same person always gets the same colour.
  const colour = parseInt(person.id.slice(0, 4), 16) % COLOURS || 0;
  return (
    <span
      className={`${styles.avatar} ${styles[`colour${colour}`]} ${isLarge ? styles.large : ''}`}
      aria-hidden
    >
      {initials(person.name)}
    </span>
  );
}

export function PersonLink({ person }: { person: Person }) {
  return (
    <Link to={`/people/${person.id}`} className={styles.person}>
      <Avatar person={person} />
      {person.name}
    </Link>
  );
}
