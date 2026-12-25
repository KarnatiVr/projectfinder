import { Link, NavLink } from 'react-router';
import { useAuth } from '@/auth/AuthContext';
import { Avatar } from './Avatar';
import styles from './Header.module.css';

function Count({ n, of }: { n: number; of: string }) {
  return n ? (
    <span className={styles.count}>
      {n > 99 ? '99+' : n}
      <span className="visually-hidden"> {of}</span>
    </span>
  ) : null;
}

export function Logo() {
  return (
    <Link to="/" className={styles.logo}>
      <img src="/icon.svg" alt="" width="28" height="28" />
      Karma Sphere
    </Link>
  );
}

export function Header() {
  const { me } = useAuth();
  const link = ({ isActive }: { isActive: boolean }) =>
    isActive ? `${styles.link} ${styles.here}` : styles.link;
  return (
    <header className={styles.header}>
      <div className={`wrap ${styles.inside}`}>
        <Logo />
        <nav className={styles.nav} aria-label="Main">
          {me && !me.is_mentor && (
            <NavLink to="/feed" className={link}>
              Matches
            </NavLink>
          )}
          <NavLink to="/projects" end className={link}>
            {me ? 'Search' : 'Projects'}
          </NavLink>
          <NavLink to="/showcase" className={link}>
            Showcase
          </NavLink>
          {me && (
            <>
              <NavLink to="/teams" className={link}>
                Teams
              </NavLink>
              <NavLink to="/requests" className={link}>
                Requests <Count n={me.requests_waiting} of="waiting for your answer" />
              </NavLink>
              {me.is_mentor && (
                <NavLink to="/reviews" className={link}>
                  Reviews <Count n={me.reviews_waiting} of="waiting for you" />
                </NavLink>
              )}
            </>
          )}
        </nav>
        <div className={styles.end}>
          {me ? (
            <>
              {me.is_mentor && (
                <Link to="/projects/new" className={`button ${styles.start}`}>
                  Start a project
                </Link>
              )}
              <Link
                to="/notifications"
                className={styles.bell}
                aria-label={`Alerts, ${me.unread} unread`}
              >
                <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden>
                  <path
                    d="M6 10a6 6 0 0 1 12 0c0 6 2.5 7 2.5 7h-17S6 16 6 10M10 20.5h4"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                <Count n={me.unread} of="unread" />
              </Link>
              <Link to="/profile" className={styles.me} aria-label="Your profile">
                <Avatar person={me} />
              </Link>
            </>
          ) : (
            <>
              <Link to="/login" className="button quiet">
                Log in
              </Link>
              <Link to="/signup" className="button">
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
