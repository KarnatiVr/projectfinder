import type { ReactNode } from 'react';

export function Loading() {
  return (
    <p className="wrap page soft" role="status">
      Loading…
    </p>
  );
}

export function Problem({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <main className="wrap page stack" role="alert">
      <h1>That didn’t load</h1>
      <p>{message}</p>
      {retry && (
        <div>
          <button className="button" onClick={retry}>
            Try again
          </button>
        </div>
      )}
    </main>
  );
}

export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="box stack">
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function FormError({ children }: { children: string }) {
  return children ? (
    <p className="notice bad" role="alert">
      {children}
    </p>
  ) : null;
}
