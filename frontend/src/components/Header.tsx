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
          {me && (
            <NavLink to="/feed" className={link}>
              Matches
            </NavLink>
          )}
          <NavLink to="/projects" end className={link}>
            {me ? 'Search' : 'Projects'}
          </NavLink>
          {me && (
            <>
              <NavLink to="/teams" className={link}>
                Teams
              </NavLink>
              <NavLink to="/requests" className={link}>
                Requests <Count n={me.requests_waiting} of="waiting for your answer" />
              </NavLink>
              <NavLink to="/notifications" className={link}>
                Alerts <Count n={me.unread} of="unread" />
              </NavLink>
            </>
          )}
        </nav>
        <div className={styles.end}>
          {me ? (
            <>
              <Link to="/projects/new" className="button">
                Start a project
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
