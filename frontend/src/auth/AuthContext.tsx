import {
  createContext,
  use,
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { api, ApiError } from '@/api/client';
import type { Catalog, Me } from '@/api/types';
import { Loading, Problem } from '@/components/Status';

interface Auth {
  me: Me | null;
  setMe: (me: Me | null) => void;
  /** Read the account again, after something that changes the counts in the header. */
  refresh: () => Promise<void>;
  logOut: () => Promise<void>;
}

const AuthContext = createContext<Auth | null>(null);
const CatalogContext = createContext<Catalog | null>(null);

/** Loads what every page needs first: who is signed in, and the lists of choices. */
export function AppData({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [catalog, setCatalog] = useState<Catalog>();
  const [problem, setProblem] = useState('');

  const refresh = useCallback(async () => {
    try {
      setMe(await api.get<Me>('/me'));
    } catch (error) {
      // Only the server can say somebody is logged out. A lost connection doesn't.
      if (error instanceof ApiError && error.status === 401) setMe(null);
    }
  }, []);

  useEffect(() => {
    const account = api.get<Me>('/me').catch((error: ApiError) => {
      if (error.status === 401) return null;
      throw error;
    });
    Promise.all([api.get<Catalog>('/catalog'), account]).then(
      ([lists, person]) => {
        setMe(person);
        setCatalog(lists);
      },
      (error: Error) => setProblem(error.message),
    );
  }, []);

  const auth = useMemo(
    () => ({
      me,
      setMe,
      refresh,
      logOut: async () => {
        await api.post('/auth/logout');
        setMe(null);
      },
    }),
    [me, refresh],
  );

  if (problem) return <Problem message={problem} retry={() => window.location.reload()} />;
  if (!catalog) return <Loading />;
  return (
    <CatalogContext value={catalog}>
      <AuthContext value={auth}>{children}</AuthContext>
    </CatalogContext>
  );
}

function required<T>(value: T | null): T {
  if (value === null) throw new Error('This component must be inside <AppData>');
  return value;
}

export const useAuth = () => required(use(AuthContext));
export const useCatalog = () => required(use(CatalogContext));

/** For pages behind `<SignedIn>`, where there is always an account. */
export const useMe = () => required(useAuth().me);
