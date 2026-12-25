import styles from './ExampleRecord.module.css';

/** What people come here for: a finished project that teammates stand behind. */
export function ExampleRecord() {
  return (
    <figure className={styles.card}>
      <figcaption className="soft small">
        Example: what your profile can show after one project
      </figcaption>
      <h3 className={styles.title}>Bus times for small towns</h3>
      <p className="soft">Finished in 6 weeks by a team of 4</p>
      <dl className={styles.facts}>
        <div>
          <dt>Role</dt>
          <dd>Frontend</dd>
        </div>
        <div>
          <dt>What I did</dt>
          <dd>Built the route search and the offline timetable in React.</dd>
        </div>
      </dl>
      <p className={styles.confirmed}>✓ Rank: Solid. Confirmed by 3 teammates</p>
    </figure>
  );
}
