import { useEffect } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { ConfirmButton } from '@/components/ConfirmButton';
import { PageTitle } from '@/components/PageTitle';
import { Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { dayNames } from '@/lib/format';
import { CheckInBox } from './CheckInBox';
import { Credits } from './Credits';
import { Links } from './Links';
import { Members } from './Members';
import { Messages } from './Messages';
import { Tasks } from './Tasks';

const REFRESH_EVERY = 30_000;

/** What every part of the team space gets. `update` shows the answer the server sent back. */
export interface TeamProps {
  space: Workspace;
  update: (space: Workspace) => void;
}

export function TeamPage() {
  const { id } = useParams();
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

  return (
    <main className="wrap page stack loose">
      <PageTitle>{project.title}</PageTitle>
      <div className="stack tight">
        <h1>{project.title}</h1>
        <p className="soft">
          {isOpen ? `Week ${space.week} of ${project.weeks}. ` : 'Finished. '}
          {isOpen && space.members.length > 1
            ? space.shared_days.length
              ? `Everyone is free ${dayNames(space.shared_days)}. `
              : 'No day suits everyone, so agree on one in the messages. '
            : ''}
          <Link to={`/projects/${project.id}`}>Project page</Link>
        </p>
      </div>
      {isOpen ? <CheckInBox {...team} /> : <Credits {...team} />}
      <div className="columns">
        <div className="stack loose">
          <Tasks {...team} />
          <Messages {...team} />
        </div>
        <div className="stack loose">
          {isOpen && <Members {...team} />}
          <Links {...team} />
          {isOpen && <Endings {...team} />}
        </div>
      </div>
    </main>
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
    <div className="stack">
      <ConfirmButton
        className="button"
        label="Finish project"
        title="Finish the project?"
        action={async () => {
          await api.post(`/projects/${project.id}/finish`);
          window.location.reload();
        }}
      >
        <p>
          Do this when the first version works. Tasks and weekly updates close, and everyone writes
          what they did so the others can confirm it.
        </p>
      </ConfirmButton>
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
    </div>
  );
}
