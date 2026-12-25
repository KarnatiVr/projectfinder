import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { api } from '@/api/client';
import type { PublicProfile } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Avatar } from '@/components/Avatar';
import { ConfirmButton } from '@/components/ConfirmButton';
import { CopyLink } from '@/components/CopyLink';
import { Dialog } from '@/components/Dialog';
import { Select, TextArea } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { ProjectLinks, Rank } from '@/components/Rank';
import { FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { count, list, recordText, shortDate } from '@/lib/format';

export function PersonPage() {
  const { id } = useParams();
  const { me } = useAuth();
  const { data: person, error, reload } = useLoad<PublicProfile>(`/people/${id}`);
  if (error && !person) return <Problem message={error.message} />;
  if (!person) return <Loading />;
  const isMe = me?.id === person.id;
  const first = person.name.split(' ')[0];

  return (
    <main className="wrap page stack loose">
      <PageTitle>{person.name}</PageTitle>
      <div className="row" style={{ gap: 24 }}>
        <Avatar person={person} isLarge />
        <div className="stack tight">
          <div className="row">
            <h1>{person.name}</h1>
            {person.is_mentor && <span className="tag violet">Mentor</span>}
          </div>
          <p className="soft">
            {[person.level, person.status, person.city].filter(Boolean).join(', ')}
          </p>
          <p>
            <strong>
              {person.is_mentor
                ? `Mentored ${count(person.mentored, 'finished project')}`
                : recordText(person.record)}
            </strong>
          </p>
        </div>
      </div>
      <div className="columns">
        <div className="stack loose">
          {person.about && <p className="keep-lines lead">{person.about}</p>}
          <section className="stack">
            <h2>Finished work</h2>
            {person.work.length ? (
              person.work.map((work) => (
                <article key={work.project_id} className="box stack tight">
                  <div className="row spread">
                    <h3>
                      <Link to={`/projects/${work.project_id}`}>{work.title}</Link>
                    </h3>
                    <Rank rank={work.rank} />
                  </div>
                  <p className="soft small">
                    {work.role}, finished {shortDate(work.finished_at)}
                  </p>
                  <p>{work.credit}</p>
                  <p className="good small">
                    <strong>Confirmed by {list(work.confirmed_by.map((mate) => mate.name))}</strong>
                  </p>
                  <ProjectLinks liveUrl={work.live_url} repoUrl={work.repo_url} />
                </article>
              ))
            ) : (
              <p className="soft">
                {isMe
                  ? 'When you finish a project and a teammate confirms your part, it appears here.'
                  : `${first} hasn’t finished a project here yet.`}
              </p>
            )}
          </section>
        </div>
        <div className="stack loose">
          <section className="stack">
            <h2>Skills</h2>
            <ul className="list">
              {person.skills.map((skill) => (
                <li key={skill.name} className="row spread">
                  {skill.name}
                  {skill.proof_url ? (
                    <a href={skill.proof_url} target="_blank" rel="noopener noreferrer nofollow">
                      See proof
                    </a>
                  ) : (
                    <span className="soft small">No proof yet</span>
                  )}
                </li>
              ))}
            </ul>
          </section>
          {person.github_login && (
            <p>
              GitHub connected:{' '}
              <a
                href={`https://github.com/${person.github_login}`}
                target="_blank"
                rel="noopener noreferrer nofollow"
              >
                {person.github_login}
              </a>
            </p>
          )}
          {!!person.languages.length && <p>Speaks {list(person.languages)}</p>}
          {isMe ? (
            <div className="row" style={{ gap: 20 }}>
              <CopyLink label="Copy link to share" />
              <Link to="/profile">Edit your profile</Link>
            </div>
          ) : (
            me && <Safety person={person} />
          )}
          {me?.is_admin && <MentorSwitch person={person} onChange={reload} />}
        </div>
      </div>
    </main>
  );
}

/** Only admins see this. */
function MentorSwitch({ person, onChange }: { person: PublicProfile; onChange: () => void }) {
  const path = `/people/${person.id}/mentor`;
  return (
    <div>
      <ConfirmButton
        className="button quiet"
        label={person.is_mentor ? 'Remove as mentor' : 'Make a mentor'}
        title={
          person.is_mentor ? `Remove ${person.name} as mentor?` : `Make ${person.name} a mentor?`
        }
        action={async () => {
          await (person.is_mentor ? api.delete(path) : api.put(path));
          onChange();
        }}
      >
        <p>
          {person.is_mentor
            ? 'They keep the teams they lead now, but can’t start new projects or review.'
            : 'They can start projects, lead teams, and review what other teams finish.'}
        </p>
      </ConfirmButton>
    </div>
  );
}

const REASONS = [
  'Rude or threatening',
  'Asked for money',
  'Fake profile or proof',
  'Spam',
  'Something else',
];

function Safety({ person }: { person: PublicProfile }) {
  const navigate = useNavigate();
  const [isReporting, setIsReporting] = useState(false);
  const [reason, setReason] = useState('');
  const [details, setDetails] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();
  const leave = () => navigate('/feed', { replace: true });

  return (
    <div className="row" style={{ gap: 20 }}>
      <ConfirmButton
        label="Block"
        title={`Block ${person.name}?`}
        action={async () => {
          await api.put(`/people/${person.id}/block`);
          await leave();
        }}
      >
        <p>
          You won’t see each other’s profiles, projects or requests. They aren’t told. You can undo
          it in your profile.
        </p>
        <p>If you’re on a team together, you both stay on it until one of you leaves.</p>
      </ConfirmButton>
      <button className="text-button danger" onClick={() => setIsReporting(true)}>
        Report
      </button>
      {isReporting && (
        <Dialog title={`Report ${person.name}`} onClose={() => setIsReporting(false)}>
          <form
            className="stack"
            onSubmit={onSubmit(async () => {
              await api.post(`/people/${person.id}/report`, { reason, details });
              await leave();
            })}
          >
            <p>Only the Karma Sphere team sees this. It also blocks them for you.</p>
            <Select
              label="What happened?"
              empty="Choose one"
              required
              options={REASONS}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
            <TextArea
              label="Details (optional)"
              maxLength={1000}
              value={details}
              onChange={(event) => setDetails(event.target.value)}
            />
            <FormError>{error}</FormError>
            <div className="row">
              <button className="button" disabled={isBusy}>
                Send report
              </button>
              <button type="button" className="button quiet" onClick={() => setIsReporting(false)}>
                Cancel
              </button>
            </div>
          </form>
        </Dialog>
      )}
    </div>
  );
}
