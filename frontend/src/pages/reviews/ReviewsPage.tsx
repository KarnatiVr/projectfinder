import { Link } from 'react-router';
import { api } from '@/api/client';
import type { ReviewCard, ReviewQueue } from '@/api/types';
import { PageTitle } from '@/components/PageTitle';
import { FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { ago } from '@/lib/format';

export function ReviewsPage() {
  const { data: queue, error, reload } = useLoad<ReviewQueue>('/reviews');
  const { run, isBusy, error: problem } = useSubmit();
  if (error && !queue) return <Problem message={error.message} retry={reload} />;
  if (!queue) return <Loading />;

  const row = (card: ReviewCard) => (
    <div className="stack tight">
      <strong>{card.title}</strong>
      <span className="soft small">
        {card.topic}, mentored by {card.mentor.name}, handed in {ago(card.submitted_at)}
      </span>
    </div>
  );
  return (
    <main className="wrap page narrow stack loose">
      <PageTitle>Reviews</PageTitle>
      <h1>Reviews</h1>
      <FormError>{problem}</FormError>
      <section className="stack">
        <h2>Yours to review</h2>
        {queue.mine.length ? (
          <ul className="list">
            {queue.mine.map((card) => (
              <li key={card.project_id} className="row spread">
                {row(card)}
                <Link className="button" to={`/reviews/${card.project_id}`}>
                  Review
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="soft">Nothing is waiting for you.</p>
        )}
      </section>
      <section className="stack">
        <h2>Looking for a reviewer</h2>
        {queue.free.length ? (
          <ul className="list">
            {queue.free.map((card) => (
              <li key={card.project_id} className="row spread">
                {row(card)}
                <button
                  className="button quiet"
                  disabled={isBusy}
                  onClick={() =>
                    void run(() => api.post(`/reviews/${card.project_id}/take`)).then(reload)
                  }
                >
                  Take it
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="soft">Every project has somebody. You never review your own teams.</p>
        )}
      </section>
    </main>
  );
}
