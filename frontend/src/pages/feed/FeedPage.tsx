import { useState, type MouseEvent } from 'react';
import { Link } from 'react-router';
import { api } from '@/api/client';
import type { Feed, Project } from '@/api/types';
import { useMe } from '@/auth/AuthContext';
import { FitReasons } from '@/components/FitReasons';
import { PageTitle } from '@/components/PageTitle';
import { ProjectCard } from '@/components/ProjectCard';
import { Empty, FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { count, dayNames, list } from '@/lib/format';
import styles from './FeedPage.module.css';

/** Below this the details would open out of sight, so a tap opens the project's own page. */
const SIDE_BY_SIDE = '(min-width: 861px)';

interface Actions {
  onSave: (project: Project) => void;
  onHide: (project: Project) => void;
}

export function FeedPage() {
  const me = useMe();
  const { data: feed, error, reload } = useLoad<Feed>('/me/feed');
  const { data: saved, reload: reloadSaved } = useLoad<Project[]>('/me/saved');
  const { run, error: problem } = useSubmit();

  async function mark(action: () => Promise<unknown>) {
    if (await run(action)) {
      reload();
      reloadSaved();
    }
  }
  const actions: Actions = {
    onSave: (project) =>
      void mark(() =>
        project.is_saved
          ? api.delete(`/projects/${project.id}/mark`)
          : api.put(`/projects/${project.id}/mark/saved`),
      ),
    onHide: (project) => void mark(() => api.put(`/projects/${project.id}/mark/hidden`)),
  };

  if (error && !feed) return <Problem message={error.message} retry={reload} />;
  if (!feed) return <Loading />;

  const groups = [
    { title: 'Best matches', projects: [...(feed.top ? [feed.top] : []), ...feed.strong] },
    { title: 'Topics you like', projects: feed.interests },
    { title: 'Only one thing missing', projects: feed.one_change },
  ].filter(({ projects }) => projects.length);

  return (
    <main className="wrap page stack loose">
      <PageTitle>Your matches</PageTitle>
      <div className="stack tight">
        <h1>Projects that match you</h1>
        <p className="soft">
          Based on {list(me.skills.slice(0, 3).map((skill) => skill.name))},{' '}
          {count(me.hours_per_week, 'hour')} a week, free {dayNames(me.days)}.{' '}
          <Link to="/profile">Change this</Link>
        </p>
      </div>
      {me.join_problem && (
        <p className="notice">
          {me.join_problem} <Link to="/profile">Go to your profile</Link>
        </p>
      )}
      <FormError>{problem}</FormError>

      {groups.length ? (
        <Matches groups={groups} {...actions} />
      ) : (
        <Empty title="No matches right now">
          <p>
            New projects appear here as soon as one matches you. Until then, search all of them, or
            start your own and let people come to you.
          </p>
          <div className="row">
            <Link className="button" to="/projects">
              Search all projects
            </Link>
            <Link className="button quiet" to="/projects/new">
              Start a project
            </Link>
          </div>
        </Empty>
      )}
      {!!saved?.length && (
        <section className="stack">
          <h2>Saved for later</h2>
          <div className="cards">
            {saved.map((project) => (
              <ProjectCard key={project.id} project={project} {...actions} />
            ))}
          </div>
        </section>
      )}
      {!!feed.hidden && (
        <p className="soft">
          You hid {count(feed.hidden, 'project')}.{' '}
          <button className="text-button" onClick={() => void mark(() => api.delete('/me/hidden'))}>
            Show them again
          </button>
        </p>
      )}
    </main>
  );
}

/** A list on the left, and why the chosen project matches on the right. */
function Matches({
  groups,
  ...actions
}: Actions & { groups: { title: string; projects: Project[] }[] }) {
  const [openId, setOpenId] = useState<string>();
  const all = groups.flatMap(({ projects }) => projects);
  const open = all.find(({ id }) => id === openId) ?? all[0];

  function choose(event: MouseEvent, project: Project) {
    const isPlainClick = !event.ctrlKey && !event.metaKey && !event.shiftKey;
    if (!isPlainClick || !window.matchMedia(SIDE_BY_SIDE).matches) return;
    event.preventDefault();
    setOpenId(project.id);
  }

  return (
    <div className={styles.matches}>
      <div className={styles.list}>
        {groups.map(({ title, projects }) => (
          <section key={title}>
            <h2>{title}</h2>
            <ul>
              {projects.map((project) => (
                <li key={project.id}>
                  <Link
                    to={`/projects/${project.id}`}
                    className={styles.item}
                    aria-current={project === open || undefined}
                    onClick={(event) => choose(event, project)}
                  >
                    <strong>{project.title}</strong>
                    <span className={styles.score}>{project.fit?.score}% match</span>
                    <span className="soft small">
                      Needs {list(project.open_roles.map((role) => role.name))}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      {open && <Details project={open} {...actions} />}
    </div>
  );
}

function Details({ project, onSave, onHide }: Actions & { project: Project }) {
  const missing = project.fit?.reasons.filter((r) => !r.is_met && r.key !== 'interest').length ?? 0;
  return (
    <section className={styles.details} aria-label={project.title} aria-live="polite">
      <div className={`stack tight ${styles.part}`}>
        <h2 className={styles.title}>{project.title}</h2>
        <p className="soft">{project.summary}</p>
        <p className="small">
          {project.level}, {count(project.hours_per_week, 'hour')} a week for{' '}
          {count(project.weeks, 'week')}
        </p>
      </div>
      {project.fit && (
        <>
          <div className={`row spread small ${styles.bar}`}>
            <span>What this project needs, and what you have</span>
            <span>Points</span>
          </div>
          <FitReasons fit={project.fit} />
        </>
      )}
      <div className={`row spread ${styles.part} ${styles.end}`}>
        <strong className={missing ? 'bad' : 'good'}>
          {missing ? `${count(missing, 'thing')} missing` : 'Good match'}
        </strong>
        <div className="row">
          <button className="button quiet" onClick={() => onHide(project)}>
            Not for me
          </button>
          <button
            className="button quiet"
            aria-pressed={project.is_saved}
            onClick={() => onSave(project)}
          >
            {project.is_saved ? 'Saved' : 'Save'}
          </button>
          <Link className="button" to={`/projects/${project.id}`}>
            See project and join
          </Link>
        </div>
      </div>
    </section>
  );
}
