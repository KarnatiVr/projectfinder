import { useEffect } from 'react';
import { Link, Outlet, ScrollRestoration, useLocation } from 'react-router';
import { useAuth } from '@/auth/AuthContext';
import { Header } from './Header';
import styles from './Layout.module.css';

export function Layout() {
  const { me, refresh } = useAuth();
  const { pathname } = useLocation();
  const isSignedIn = me !== null;

  // Keeps the counts in the header current as people move around.
  useEffect(() => {
    if (isSignedIn) void refresh();
  }, [isSignedIn, pathname, refresh]);

  return (
    <div className={styles.layout}>
      <Header />
      <div className={styles.content}>
        <Outlet />
      </div>
      <footer className={styles.footer}>
        <div className="wrap row spread">
          <p className="soft small">Karma Sphere. Build it together, and have it count.</p>
          <div className="row" style={{ gap: 20 }}>
            <Link to="/privacy">Privacy</Link>
            <Link to="/terms">Terms</Link>
          </div>
        </div>
      </footer>
      <ScrollRestoration />
    </div>
  );
}
