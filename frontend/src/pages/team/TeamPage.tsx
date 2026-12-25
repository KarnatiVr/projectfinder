import { useEffect } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { ConfirmButton } from '@/components/ConfirmButton';
import { PageTitle } from '@/components/PageTitle';
import { Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { Requirements } from '@/components/Requirements';
import { ActivityBox } from './ActivityBox';
import { CheckInBox } from './CheckInBox';
import { Credits } from './Credits';
import { Links } from './Links';
import { Members } from './Members';
import { Messages } from './Messages';
import { NextStep } from './NextStep';
import { Setup } from './Setup';
import { Tasks } from './Tasks';
import styles from './Team.module.css';

const REFRESH_EVERY = 30_000;

/** What every part of the team space gets. `update` shows the answer the server sent back. */
export interface TeamProps {
  space: Workspace;
  update: (space: Workspace) => void;
}

export function TeamPage() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const { data: space, error, setData, reload } = useLoad<Workspace>(`/teams/${id}`);

  // Teammates' changes show up without a refresh button, but not from a hidden tab.
  useEffect(() => {
    const timer = setInterval(
      () => document.visibilityState === 'visible' && reload(),
      REFRESH_EVERY,
    );
    return () => clearInterval(timer);
  }, [reload]);

  if (error && !space) return <Problem message={error.message} />;
  if (!space) return <Loading />;
  const { project } = space;
  const team = { space, update: setData };
  const isOpen = project.status === 'open';
  const setUp = space.setup.filter((step) => step.is_done).length;
  const tabs = [
    { key: 'tasks', label: 'Tasks' },
    { key: 'setup', label: `Setup ${setUp}/${space.setup.length}` },
    { key: 'goal', label: 'What to build' },
    { key: 'team', label: 'Team' },
    { key: 'messages', label: 'Messages' },
  ];
  const tab = tabs.find(({ key }) => key === params.get('tab'))?.key ?? 'tasks';

  return (
    <main className="wrap page stack loose">
      <PageTitle>{project.title}</PageTitle>
      <div className="stack tight">
        <h1>{project.title}</h1>
        <p className="soft">
          {isOpen && `Week ${space.week} of ${project.weeks}. `}
          {project.status === 'finished' && 'Finished. '}
          {space.is_owner ? 'You’re the mentor. ' : `Mentor: ${project.owner.name}. `}
          <Link to={`/projects/${project.id}`}>Project page</Link>
        </p>
      </div>
      {project.status === 'finished' ? <Credits {...team} /> : <NextStep {...team} />}
      {isOpen && <CheckInBox {...team} />}
      <nav className={styles.tabs} aria-label="Team space">
        {tabs.map(({ key, label }) => (
          <Link
            key={key}
            to={`?tab=${key}`}
            replace
            preventScrollReset
            aria-current={key === tab ? 'page' : undefined}
          >
            {label}
          </Link>
        ))}
      </nav>
      {tab === 'tasks' && <Tasks {...team} />}
      {tab === 'setup' && <Setup {...team} />}
      {tab === 'goal' && <Goal space={space} />}
      {tab === 'messages' && <Messages {...team} />}
      {tab === 'team' && (
        <div className="columns">
          <Members {...team} />
          <div className="stack loose">
            <ActivityBox {...team} />
            <Links {...team} />
            {isOpen && <Endings {...team} />}
          </div>
        </div>
      )}
    </main>
  );
}

function Goal({ space }: { space: Workspace }) {
  return (
    <section className="stack">
      <h2>What to build</h2>
      <p className="keep-lines lead">{space.project.summary}</p>
      <h3>It’s finished when</h3>
      <Requirements items={space.requirements} />
      <p className="soft">The reviewer tests each of these before the project is approved.</p>
    </section>
  );
}

function Endings({ space }: TeamProps) {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const { project, is_owner: isOwner } = space;
  if (!isOwner) {
    return (
      <div>
        <ConfirmButton
          label="Leave this team"
          title={`Leave ${project.title}?`}
          action={async () => {
            await api.post(`/teams/${project.id}/leave`);
            await refresh();
            await navigate('/teams', { replace: true });
          }}
        >
          <p>
            {space.can_leave_freely
              ? 'You can leave now without a mark on your profile. Your role opens up for someone else.'
              : 'Your trial week is over, so your profile will show that you left one project midway.'}
          </p>
        </ConfirmButton>
      </div>
    );
  }
  return (
    <div>
      <ConfirmButton
        label="Close without finishing"
        title="Close the project?"
        action={async () => {
          await api.post(`/projects/${project.id}/close`);
          await refresh();
          await navigate('/teams', { replace: true });
        }}
      >
        <p>
          The team space disappears for everyone and can’t be opened again. Nobody gets a mark on
          their profile.
        </p>
      </ConfirmButton>
    </div>
  );
}
