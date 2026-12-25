import { useEffect } from 'react';
import { Link } from 'react-router';
import { api } from '@/api/client';
import type { Notification } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { PageTitle } from '@/components/PageTitle';
import { Empty, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { ago } from '@/lib/format';

export function NotificationsPage() {
  const { data: news, error, reload } = useLoad<Notification[]>('/me/notifications');
  const { refresh } = useAuth();
  const hasUnread = news?.some((item) => !item.read_at) ?? false;

  // Seeing them is reading them. They stay marked "New" until the next visit.
  useEffect(() => {
    if (hasUnread) void api.post('/me/notifications/read').then(refresh, () => undefined);
  }, [hasUnread, refresh]);

  if (error && !news) return <Problem message={error.message} retry={reload} />;
  if (!news) return <Loading />;
  return (
    <main className="wrap page narrow stack">
      <PageTitle>Alerts</PageTitle>
      <h1>Alerts</h1>
      {news.length ? (
        <ul className="list">
          {news.map((item) => (
            <li key={item.id} className="stack tight">
              <div className="row">
                <Link to={item.path}>{item.text}</Link>
                {!item.read_at && <span className="tag violet">New</span>}
              </div>
              <span className="soft small">{ago(item.created_at)}</span>
            </li>
          ))}
        </ul>
      ) : (
        <Empty title="Nothing yet">
          <p>Answers to your requests and changes in your teams show up here.</p>
        </Empty>
      )}
    </main>
  );
}
