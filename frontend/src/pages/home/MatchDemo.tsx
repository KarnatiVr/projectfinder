import { useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '@/auth/AuthContext';
import { MatchLines } from '@/components/MatchLines';
import styles from './MatchDemo.module.css';

const NEEDS = [
  { key: 'react', label: 'React', text: 'Knows React' },
  { key: 'git', label: 'Git', text: 'Knows Git' },
  { key: 'testing', label: 'Testing', text: 'Knows testing' },
  { key: 'hours', label: '6+ hours a week', text: 'Has 6 hours a week' },
  { key: 'tuesday', label: 'Free on Tuesdays', text: 'Free on Tuesdays' },
  { key: 'saturday', label: 'Free on Saturdays', text: 'Free on Saturdays' },
  { key: 'telugu', label: 'Telugu', text: 'Speaks Telugu' },
];
const GOOD_ENOUGH = 5;

/** Shows what matching means before anybody signs up. An example, not a real project. */
export function MatchDemo() {
  const { me } = useAuth();
  const [chosen, setChosen] = useState(['react', 'git', 'hours', 'tuesday', 'telugu']);
  const missing = NEEDS.filter(({ key }) => !chosen.includes(key));
  const matched = NEEDS.length - missing.length;
  const isGood = matched >= GOOD_ENOUGH;

  function toggle(key: string) {
    setChosen(chosen.includes(key) ? chosen.filter((other) => other !== key) : [...chosen, key]);
  }

  return (
    <section className={styles.demo}>
      <div className={`stack ${styles.choices}`}>
        <h2>See how matching works</h2>
        <div className="row">
          {NEEDS.map(({ key, label }) => (
            <button
              key={key}
              className="chip"
              aria-pressed={chosen.includes(key)}
              onClick={() => toggle(key)}
            >
              {label}
            </button>
          ))}
        </div>
        <p className="soft">
          Tap what’s true for you. When you sign up, we compare your profile with every open project
          like this.
        </p>
      </div>
      <div className={styles.result}>
        <div className={`row spread ${styles.bar}`}>
          <h3>Example: a bus timetable app needs a frontend developer</h3>
          <span className={styles.count} role="status">
            {matched} of {NEEDS.length} match
          </span>
        </div>
        <MatchLines
          lines={NEEDS.map(({ key, text }) => {
            const isMet = chosen.includes(key);
            return { key, text, isMet, note: isMet ? 'You have it' : 'Missing' };
          })}
        />
        <div className={`row spread ${styles.bar}`}>
          <div>
            <strong className={isGood ? 'good' : 'bad'}>
              {!missing.length
                ? 'You match everything'
                : isGood
                  ? 'Good match'
                  : 'Not a good match yet'}
            </strong>
            <p className="soft small">
              {!missing.length
                ? 'You have all this role needs.'
                : isGood
                  ? `You’re only missing the ${missing.length === 1 ? 'one' : 'two'} in red. You can still ask to join.`
                  : 'We’d show you better matches first.'}
            </p>
          </div>
          <Link className="button" to={me ? '/feed' : '/signup'}>
            {me ? 'See your matches' : 'Sign up to see your matches'}
          </Link>
        </div>
      </div>
    </section>
  );
}
