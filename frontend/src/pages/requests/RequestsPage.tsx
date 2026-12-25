import { Link } from 'react-router';
import { api } from '@/api/client';
import type { ReceivedRequest, Requests, SentRequest } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { PersonLink } from '@/components/Avatar';
import { FitReasons } from '@/components/FitReasons';
import { PageTitle } from '@/components/PageTitle';
import { FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { ago, list, recordText } from '@/lib/format';

const ANSWERS: Record<SentRequest['status'], [text: string, colour: string]> = {
  pending: ['Waiting', 'violet'],
  accepted: ['Accepted', 'good'],
  declined: ['Not this time', ''],
  withdrawn: ['Withdrawn', ''],
};

export function RequestsPage() {
  const { data, error, reload } = useLoad<Requests>('/requests');
  const { refresh } = useAuth();
  if (error && !data) return <Problem message={error.message} retry={reload} />;
  if (!data) return <Loading />;

  function onAnswer() {
    reload();
    void refresh();
  }
  return (
    <main className="wrap page stack loose">
      <PageTitle>Requests</PageTitle>
      <h1>Requests</h1>
      <section className="stack">
        <h2>People who want to join you</h2>
        {data.received.length ? (
          data.received.map((request) => (
            <Received key={request.id} request={request} onAnswer={onAnswer} />
          ))
        ) : (
          <p className="soft">Nobody is waiting for an answer.</p>
        )}
      </section>
      <section className="stack">
        <h2>Projects you asked to join</h2>
        {data.sent.length ? (
          <ul className="list">
            {data.sent.map((request) => (
              <Sent key={request.id} request={request} onChange={reload} />
            ))}
          </ul>
        ) : (
          <p className="soft">
            None yet. <Link to="/feed">See projects that match you</Link>
          </p>
        )}
      </section>
    </main>
  );
}

function Received({ request, onAnswer }: { request: ReceivedRequest; onAnswer: () => void }) {
  const { applicant } = request;
  const { run, isBusy, error } = useSubmit();
  const answer = (path: string) =>
    void run(() => api.post(`/requests/${request.id}/${path}`)).then(onAnswer);
  const proven = applicant.skills.filter((skill) => skill.proof_url);
  return (
    <article className="box columns">
      <div className="stack">
        <div className="stack tight">
          <PersonLink person={applicant} />
          <p>
            Wants to be <strong>{request.role}</strong> on{' '}
            <Link to={`/projects/${request.project_id}`}>{request.project_title}</Link>
          </p>
          <p className="soft small">
            {[applicant.level, applicant.status, applicant.city].filter(Boolean).join(', ')}.{' '}
            {recordText(applicant.record)}. Asked {ago(request.created_at)}.
          </p>
        </div>
        <p className="keep-lines">{request.note}</p>
        {!!proven.length && (
          <p className="small">
            <span className="soft">Proof: </span>
            {proven.map((skill, index) => (
              <span key={skill.name}>
                {index > 0 && ', '}
                <a href={skill.proof_url} target="_blank" rel="noopener noreferrer nofollow">
                  {skill.name}
                </a>
              </span>
            ))}
          </p>
        )}
        {proven.length < applicant.skills.length && (
          <p className="small">
            <span className="soft">Without proof: </span>
            {list(applicant.skills.filter((skill) => !skill.proof_url).map((skill) => skill.name))}
          </p>
        )}
        <FormError>{error}</FormError>
        <div className="row">
          <button className="button" disabled={isBusy} onClick={() => answer('accept')}>
            Accept
          </button>
          <button className="button quiet" disabled={isBusy} onClick={() => answer('decline')}>
            Decline
          </button>
        </div>
      </div>
      <div className="stack">
        <h3>{request.fit.score}% match</h3>
        <FitReasons fit={request.fit} forOwner />
      </div>
    </article>
  );
}

function Sent({ request, onChange }: { request: SentRequest; onChange: () => void }) {
  const { run, isBusy, error } = useSubmit();
  const [text, colour] = ANSWERS[request.status];
  return (
    <li className="stack tight">
      <div className="row spread">
        <div>
          {request.status === 'accepted' ? (
            <Link to={`/team/${request.project_id}`}>{request.project_title}</Link>
          ) : (
            <Link to={`/projects/${request.project_id}`}>{request.project_title}</Link>
          )}
          <p className="soft small">
            {request.role}, asked {ago(request.created_at)}
          </p>
        </div>
        <div className="row" style={{ gap: 16 }}>
          {request.status === 'pending' && (
            <button
              className="text-button"
              disabled={isBusy}
              onClick={() =>
                void run(() => api.post(`/requests/${request.id}/withdraw`)).then(onChange)
              }
            >
              Withdraw
            </button>
          )}
          <span className={`tag ${colour}`}>{text}</span>
        </div>
      </div>
      <FormError>{error}</FormError>
    </li>
  );
}
