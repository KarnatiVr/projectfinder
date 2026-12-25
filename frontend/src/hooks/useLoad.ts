import { useCallback, useEffect, useState } from 'react';
import { api, ApiError } from '@/api/client';

interface Loaded<T> {
  path: string;
  data?: T;
  error?: ApiError;
}

/** Reads `path` from the API, and again when it changes or `reload` is called. */
export function useLoad<T>(path: string) {
  const [state, setState] = useState<Loaded<T>>({ path });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let isCurrent = true;
    api.get<T>(path).then(
      (data) => isCurrent && setState({ path, data }),
      (error: ApiError) => {
        // Keep what is already on screen when only a refresh failed.
        if (isCurrent)
          setState((old) => ({ path, data: old.path === path ? old.data : undefined, error }));
      },
    );
    return () => {
      isCurrent = false;
    };
  }, [path, version]);

  const isFresh = state.path === path;
  return {
    data: isFresh ? state.data : undefined,
    error: isFresh ? state.error : undefined,
    setData: useCallback((data: T) => setState({ path, data }), [path]),
    reload: useCallback(() => setVersion((old) => old + 1), []),
  };
}
