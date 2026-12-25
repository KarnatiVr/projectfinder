import { useEffect } from 'react';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { ago, count } from '@/lib/format';
import styles from './ActivityBox.module.css';
import type { TeamProps } from './TeamPage';

const STALE_AFTER = 6 * 60 * 60 * 1000;

/** What reached the main branch lately. For noticing a stuck team, not for comparing people. */
export function ActivityBox({ space, update }: TeamProps) {
  const { activity, project } = space;
  const { run, isBusy, error } = useSubmit();
  const path = `/teams/${project.id}/activity`;
  const hasRepo = space.setup.some((step) => step.key === 'repo' && step.is_done);
  const checkedAt = activity.checked_at;

  // The daily job keeps this fresh. This covers a team that just connected its repository.
  useEffect(() => {
    if (!hasRepo || project.status !== 'open') return;
    if (checkedAt && Date.now() - new Date(checkedAt).getTime() < STALE_AFTER) return;
    api.post<Workspace>(path).then(update, () => undefined);
  }, [hasRepo, checkedAt, path, project.status, update]);

  if (!hasRepo) {
    return (
      <section className="stack">
        <h2>Work on GitHub</h2>
        <p className="soft">Shows up once the team has connected its repository.</p>
      </section>
    );
  }
  const total = activity.days.reduce((sum, day) => sum + day.commits, 0);
  const most = Math.max(1, ...activity.days.map((day) => day.commits));
  return (
    <section className="stack">
      <div className="row spread">
        <h2>Work on GitHub</h2>
        <button
          className="text-button"
          disabled={isBusy}
          onClick={() => void run(async () => update(await api.post<Workspace>(path)))}
        >
          Check now
        </button>
      </div>
      <div
        className={styles.chart}
        role="img"
        aria-label={`${count(total, 'commit')} in the last 14 days`}
      >
        {activity.days.map(({ day, commits }) => (
          <span
            key={day}
            title={`${new Date(day).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}: ${count(commits, 'commit')}`}
          >
            <i
              className={commits ? styles.some : ''}
              style={{ height: commits ? `${12 + (commits / most) * 88}%` : 4 }}
            />
          </span>
        ))}
      </div>
      <p className="small">
        {count(total, 'commit')} in the last 14 days.
        <span className="soft">
          {activity.last_commit_at ? ` Last one ${ago(activity.last_commit_at)}.` : ''}
        </span>
      </p>
      {activity.is_quiet && (
        <p className="notice bad small">
          No new code for 3 days.{' '}
          {space.is_owner ? 'Ask if they’re stuck.' : 'Stuck? Tell your mentor.'}
        </p>
      )}
      <FormError>{error}</FormError>
    </section>
  );
}
