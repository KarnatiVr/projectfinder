import { Navigate, Outlet, useLocation } from 'react-router';
import { useAuth } from './AuthContext';

/** Pages that need an account, and a finished profile unless it is the page for finishing it. */
export function SignedIn() {
  const { me } = useAuth();
  const { pathname, search } = useLocation();
  const next = `?next=${encodeURIComponent(pathname + search)}`;
  if (!me) return <Navigate to={`/login${next}`} replace />;
  if (!me.is_onboarded && pathname !== '/welcome')
    return <Navigate to={`/welcome${next}`} replace />;
  return <Outlet />;
}
