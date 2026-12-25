import { Link } from 'react-router';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { ConfirmButton } from '@/components/ConfirmButton';
import type { TeamProps } from './TeamPage';

/** One strip that always answers "what now?", for a teammate or for the mentor. */
export function NextStep({ space, update }: TeamProps) {
  const { project, review } = space;
  if (project.status === 'review') {
    return (
      <div className="box stack tight">
        <h2>Handed in for review</h2>
        <p>
          {review?.reviewer
            ? `${review.reviewer.name} is reviewing it. You’ll get an alert with the answer.`
            : 'It’s waiting for a mentor who wasn’t on this team. You’ll get an alert with the answer.'}
        </p>
        <p className="soft">Nothing can change until then, except your messages.</p>
      </div>
    );
  }
  const wasSentBack = review?.decided_at && !review.is_approved;
  return (
    <>
      {wasSentBack && (
        <div className="notice bad stack tight">
          <strong>{review.reviewer?.name ?? 'The reviewer'} asked for more work</strong>
          <p className="keep-lines">{review.feedback}</p>
        </div>
      )}
      {space.submit_problem ? (
        <Now space={space} />
      ) : (
        <div className="frame box row spread">
          <div className="stack tight">
            <h2>Ready to hand in</h2>
            <p className="soft">
              Setup and tasks are finished. A mentor from outside the team reviews it.
            </p>
          </div>
          <ConfirmButton
            className="button"
            label="Hand in for review"
            title="Hand in the project?"
            action={async () => update(await api.post<Workspace>(`/teams/${project.id}/submit`))}
          >
            <p>
              We check your pipeline, your SonarQube scan and your live site once more. It can take
              a minute if your site is asleep.
            </p>
            <p>The reviewer tests every requirement. Nothing can change while they do.</p>
          </ConfirmButton>
        </div>
      )}
    </>
  );
}

function Now({ space }: { space: Workspace }) {
  const step = space.setup.find((one) => !one.is_done);
  let text = '';
  let tab = 'tasks';
  if (space.is_owner) {
    if (space.members.length < 2) {
      return (
        <p className="notice">
          <strong>Next:</strong> build your team. <Link to="/requests">See who asked to join</Link>
        </p>
      );
    }
    if (!space.tasks.length) text = 'add the first tasks, so the team can start.';
  } else if (step) {
    text = `${step.name.charAt(0).toLowerCase()}${step.name.slice(1)}.`;
    tab = 'setup';
  } else if (space.tasks.some((task) => task.stage !== 'done')) {
    text = 'finish the open tasks. Then you can hand in the project.';
  }
  return text ? (
    <p className="notice">
      <strong>Next:</strong> {text} <Link to={`?tab=${tab}`}>Go there</Link>
    </p>
  ) : null;
}
