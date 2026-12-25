import { Link } from 'react-router';
import { PageTitle } from '@/components/PageTitle';

export function NotFoundPage() {
  return (
    <main className="wrap page stack">
      <PageTitle>Page not found</PageTitle>
      <h1>There’s no page here</h1>
      <p>The link may be old, or missing a letter.</p>
      <p>
        <Link to="/projects">See open projects</Link>
      </p>
    </main>
  );
}
