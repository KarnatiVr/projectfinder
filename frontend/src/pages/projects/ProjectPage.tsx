import { useState } from 'react';
import { Link, useLocation, useParams } from 'react-router';
import { api } from '@/api/client';
import type { ProjectDetail } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { PersonLink } from '@/components/Avatar';
import { CopyLink } from '@/components/CopyLink';
import { TextArea } from '@/components/Fields';
import { FitReasons } from '@/components/FitReasons';
import { PageTitle } from '@/components/PageTitle';
import { ProjectLinks, Rank, RANK_MEANS } from '@/components/Rank';
import { Requirements } from '@/components/Requirements';
import { FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { count, dayNames, list } from '@/lib/format';

export function ProjectPage() {
  const { id } = useParams();
  const { data: project, error, reload } = useLoad<ProjectDetail>(`/projects/${id}`);
  if (error && !project) return <Problem message={error.message} />;
  if (!project) return <Loading />;

  const facts = [
    ['Level', project.level],
    ['Time', `${count(project.hours_per_week, 'hour')} a week for ${count(project.weeks, 'week')}`],
    ['Working days', dayNames(project.days)],
    ['Languages', list(project.languages)],
  ];
  return (
    <main className="wrap page">
      <PageTitle>{project.title}</PageTitle>
      <div className="columns">
        <div className="stack loose">
          <div className="stack">
            <p className="soft">{project.topic}</p>
            <h1>{project.title}</h1>
            <p className="keep-lines lead">{project.summary}</p>
            <div>
              <CopyLink label="Copy link to share" />
            </div>
          </div>
          <section className="stack">
            <h2>{project.status === 'finished' ? 'What it does' : 'It’s finished when'}</h2>
            <Requirements items={project.requirements} />
          </section>
          <dl className="list">
            {facts.map(([name, value]) => (
              <div key={name} className="row spread">
                <dt className="soft">{name}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <section className="stack">
            <h2>The team</h2>
            <ul className="list">
              {project.roles.slice(1).map((role) => (
                <li key={role.id} className="row spread">
                  <div className="stack tight">
                    <strong>{role.name}</strong>
                    {!!role.skills.length && (
                      <span className="soft small">{list(role.skills)}</span>
                    )}
                  </div>
                  {role.member ? (
                    <PersonLink person={role.member} />
                  ) : (
                    <span className="tag violet">Open</span>
                  )}
                </li>
              ))}
            </ul>
          </section>
          <section className="stack">
            <h2>The mentor</h2>
            <div>
              <PersonLink person={project.owner} />
              <p className="soft">
                Writes the requirements and tasks, and helps when the team is stuck.
              </p>
            </div>
          </section>
        </div>
        <div className="stack">
          <Join project={project} onChange={reload} />
          {project.fit && (
            <section className="box stack">
              <h2>{project.fit.score}% match</h2>
              <FitReasons fit={project.fit} />
            </section>
          )}
        </div>
      </div>
    </main>
  );
}

/** What this person can do about the project right now. */
function Join({ project, onChange }: { project: ProjectDetail; onChange: () => void }) {
  const { me } = useAuth();
  const { pathname } = useLocation();
  const { run, isBusy, error } = useSubmit();

  if (project.status === 'review') {
    return (
      <section className="box stack">
        <h2>Being reviewed</h2>
        <p>The team handed it in, and a mentor is testing it.</p>
        {['owner', 'member'].includes(project.my_place) && (
          <Link className="button" to={`/team/${project.id}`}>
            Open the team space
          </Link>
        )}
      </section>
    );
  }
  if (project.status !== 'open') {
    return (
      <section className="box stack">
        <div className="row spread">
          <h2>Finished</h2>
          {project.rank && <Rank rank={project.rank} />}
        </div>
        <p>{RANK_MEANS[project.rank]} Tested by a mentor from outside the team.</p>
        <ProjectLinks liveUrl={project.live_url} repoUrl={project.repo_url} />
      </section>
    );
  }
  if (project.my_place === 'owner' || project.my_place === 'member') {
    return (
      <section className="box stack">
        <h2>{project.my_place === 'owner' ? 'This is your project' : 'You’re on this team'}</h2>
        <Link className="button" to={`/team/${project.id}`}>
          Open the team space
        </Link>
        {project.my_place === 'owner' && <Link to="/requests">See who asked to join</Link>}
      </section>
    );
  }
  if (project.my_place === 'pending') {
    return (
      <section className="box stack">
        <h2>You asked to join</h2>
        <p>{project.owner.name} has your request. The answer will show up in your alerts.</p>
        <FormError>{error}</FormError>
        <button
          className="button quiet"
          disabled={isBusy}
          onClick={() =>
            void run(() => api.post(`/requests/${project.my_request_id}/withdraw`)).then(onChange)
          }
        >
          Withdraw request
        </button>
      </section>
    );
  }
  if (!project.open_roles.length) {
    return (
      <section className="box stack">
        <h2>The team is full</h2>
        <p>
          <Link to="/projects">See other open projects</Link>
        </p>
      </section>
    );
  }
  if (!me) {
    return (
      <section className="box stack">
        <h2>Want to join?</h2>
        <p>Create a free account to see how well you match and ask to join.</p>
        <Link className="button" to={`/signup?next=${pathname}`}>
          Sign up to join
        </Link>
        <Link to={`/login?next=${pathname}`}>I have an account</Link>
      </section>
    );
  }
  if (!me.can_join) {
    return (
      <section className="box stack">
        <h2>One thing before you join</h2>
        <p>{me.join_problem}</p>
        <Link className="button" to={me.is_onboarded ? '/profile' : `/welcome?next=${pathname}`}>
          Go to your profile
        </Link>
      </section>
    );
  }
  return <AskForm project={project} onChange={onChange} />;
}

function AskForm({ project, onChange }: { project: ProjectDetail; onChange: () => void }) {
  const [roleId, setRoleId] = useState(
    project.open_roles.length === 1 ? project.open_roles[0]?.id : undefined,
  );
  const [note, setNote] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();
  return (
    <form
      className="box stack"
      onSubmit={onSubmit(async () => {
        if (!roleId) throw new Error('Pick the role you want.');
        await api.post(`/projects/${project.id}/requests`, { role_id: roleId, note });
        onChange();
      })}
    >
      <h2>Ask to join</h2>
      <fieldset className="stack" style={{ gap: 10 }}>
        <legend style={{ padding: 0, marginBottom: 6, fontWeight: 600 }}>Your role</legend>
        {project.open_roles.map((role) => (
          <label key={role.id} className="option">
            <input
              type="radio"
              name="role"
              checked={roleId === role.id}
              onChange={() => setRoleId(role.id)}
            />
            <span>
              <strong>{role.name}</strong>
              <br />
              <span className="soft small">{list(role.skills)}</span>
            </span>
          </label>
        ))}
      </fieldset>
      <TextArea
        label={`A note to ${project.owner.name}`}
        hint="Why this project, and what you’d start with."
        required
        maxLength={600}
        value={note}
        onChange={(event) => setNote(event.target.value)}
      />
      <FormError>{error}</FormError>
      <button className="button" disabled={isBusy}>
        Send request
      </button>
      <p className="soft small">If they say yes, you both have a week to try it out.</p>
    </form>
  );
}
