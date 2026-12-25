import { useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { api } from '@/api/client';
import type { ReviewDetail } from '@/api/types';
import { useAuth, useCatalog } from '@/auth/AuthContext';
import { PersonLink } from '@/components/Avatar';
import { TextArea } from '@/components/Fields';
import { MatchLines } from '@/components/MatchLines';
import { PageTitle } from '@/components/PageTitle';
import { ProjectLinks, RANK_MEANS } from '@/components/Rank';
import { FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { count } from '@/lib/format';

export function ReviewPage() {
  const { id } = useParams();
  const { data: review, error } = useLoad<ReviewDetail>(`/reviews/${id}`);
  if (error && !review) return <Problem message={error.message} />;
  if (!review) return <Loading />;
  const link = (key: string) => review.setup.find((step) => step.key === key)?.url ?? '';

  return (
    <main className="wrap page stack loose">
      <PageTitle>{`Review ${review.title}`}</PageTitle>
      <div className="stack">
        <h1>Review {review.title}</h1>
        <p className="lead keep-lines">{review.summary}</p>
        <p className="soft">
          {review.level}, {count(review.weeks, 'week')}, mentored by {review.mentor.name}
        </p>
        <ProjectLinks liveUrl={link('live')} repoUrl={link('repo')} />
      </div>
      {review.earlier_feedback && (
        <div className="notice stack tight">
          <strong>What the team was asked to fix last time</strong>
          <p className="keep-lines">{review.earlier_feedback}</p>
        </div>
      )}
      <div className="columns">
        <Decide review={review} />
        <div className="stack loose">
          <Found review={review} scanUrl={link('scan')} />
          <section className="stack">
            <h2>Who did what</h2>
            <ul className="list">
              {review.team.map(({ person, role, tasks, commits }) => (
                <li key={person.id}>
                  <PersonLink person={person} />
                  <p className="soft small">
                    {role}, {count(tasks, 'task')}, {count(commits, 'commit')}
                  </p>
                </li>
              ))}
            </ul>
          </section>
          <section className="stack">
            <h2>Tasks</h2>
            <ul className="list">
              {review.tasks.map((task) => (
                <li key={task.id} className="stack tight">
                  <span>{task.title}</span>
                  <a
                    className="small"
                    href={task.commit_url}
                    target="_blank"
                    rel="noopener noreferrer nofollow"
                  >
                    See the commit
                  </a>
                  {task.commit_author && (
                    <span className="small bad">Commit made by {task.commit_author}</span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </main>
  );
}

function Found({ review: { evidence }, scanUrl }: { review: ReviewDetail; scanUrl: string }) {
  const { lines, gate, bugs, vulnerabilities, smells, coverage } = evidence;
  return (
    <section className="stack">
      <h2>What our checks found</h2>
      {evidence.is_tiny && (
        <p className="notice bad">
          Only {count(lines, 'line')} of code. SonarQube passes an almost empty project, so look
          closely at whether this does what it promised.
        </p>
      )}
      <MatchLines
        lines={[
          { key: 'pipeline', isMet: true, text: 'Pipeline passes', note: '' },
          { key: 'live', isMet: true, text: 'Site opens', note: '' },
          {
            key: 'gate',
            isMet: gate === 'OK',
            isOptional: true,
            text: gate === 'OK' ? 'SonarQube gate passed' : 'SonarQube has no verdict yet',
            note: '',
          },
          { key: 'bugs', isMet: !bugs, text: 'Bugs found', note: bugs },
          {
            key: 'security',
            isMet: !vulnerabilities,
            text: 'Security problems',
            note: vulnerabilities,
          },
          { key: 'smells', isMet: !smells, isOptional: true, text: 'Untidy code', note: smells },
          {
            key: 'tests',
            isMet: (coverage ?? 0) >= 60,
            isOptional: true,
            text: 'Code covered by tests',
            note: coverage === null ? 'not measured' : `${Math.round(coverage)}%`,
          },
          { key: 'lines', isMet: !evidence.is_tiny, text: 'Lines of code', note: lines },
        ]}
      />
      {scanUrl && (
        <a href={scanUrl} target="_blank" rel="noopener noreferrer nofollow">
          Open it on SonarQube
        </a>
      )}
    </section>
  );
}

function Decide({ review }: { review: ReviewDetail }) {
  const { ranks } = useCatalog();
  const { refresh } = useAuth();
  const navigate = useNavigate();
  const [met, setMet] = useState<string[]>([]);
  const [rank, setRank] = useState('');
  const [feedback, setFeedback] = useState('');
  const { run, isBusy, error } = useSubmit();
  const isAllMet = met.length === review.requirements.length;

  const decide = (isApproved: boolean) =>
    void run(async () => {
      if (isApproved && !rank) throw new Error('Choose a rank.');
      if (!feedback.trim()) throw new Error('Write feedback for the team.');
      await api.post(`/reviews/${review.project_id}/decision`, {
        is_approved: isApproved,
        met,
        rank: isApproved ? rank : null,
        feedback,
      });
      await refresh();
      await navigate('/reviews', { replace: true });
    });

  if (!review.is_mine) {
    return <p className="notice">Another mentor is reviewing this one.</p>;
  }
  return (
    <div className="stack loose">
      <fieldset className="stack" style={{ gap: 10 }}>
        <legend style={{ padding: 0, marginBottom: 12 }}>
          <h2>Try each requirement on the live site</h2>
          <p className="soft">Tick it only if it really works.</p>
        </legend>
        {review.requirements.map(({ id, text }) => (
          <label key={id} className="option">
            <input
              type="checkbox"
              checked={met.includes(id)}
              onChange={() =>
                setMet(met.includes(id) ? met.filter((other) => other !== id) : [...met, id])
              }
            />
            {text}
          </label>
        ))}
      </fieldset>
      {isAllMet && (
        <fieldset className="stack" style={{ gap: 10 }}>
          <legend style={{ padding: 0, marginBottom: 12 }}>
            <h2>How good is it?</h2>
          </legend>
          {ranks.map((name) => (
            <label key={name} className="option">
              <input
                type="radio"
                name="rank"
                checked={rank === name}
                onChange={() => setRank(name)}
              />
              <span>
                <strong>{name}</strong>
                <br />
                <span className="soft small">{RANK_MEANS[name]}</span>
              </span>
            </label>
          ))}
        </fieldset>
      )}
      <TextArea
        label="Feedback for the team"
        hint="What they did well, and what to do better or fix. They all read this."
        rows={6}
        maxLength={2000}
        value={feedback}
        onChange={(event) => setFeedback(event.target.value)}
      />
      <FormError>{error}</FormError>
      <div className="row">
        <button className="button" disabled={isBusy || !isAllMet} onClick={() => decide(true)}>
          Approve and publish
        </button>
        <button className="button quiet" disabled={isBusy} onClick={() => decide(false)}>
          Send back to the team
        </button>
      </div>
      {!isAllMet && <p className="soft small">You can approve it once every requirement works.</p>}
    </div>
  );
}
