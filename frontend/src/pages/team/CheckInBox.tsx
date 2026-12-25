import { useState } from 'react';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { Field } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import type { TeamProps } from './TeamPage';

/** Once a week. It disappears as soon as you've done it. */
export function CheckInBox({ space, update }: TeamProps) {
  const [report, setReport] = useState({ done: '', next_up: '', blocker: '' });
  const { onSubmit, isBusy, error } = useSubmit();
  const [isOpen, setIsOpen] = useState(false);
  if (!space.members.find((member) => member.is_me)?.needs_check_in) return null;
  if (!isOpen) {
    return (
      <div className="box row spread">
        <div className="stack tight">
          <strong>Your update for this week is due</strong>
          <span className="soft small">
            Two lines. Miss two weeks in a row and your role can go to someone else.
          </span>
        </div>
        <button className="button quiet" onClick={() => setIsOpen(true)}>
          Write update
        </button>
      </div>
    );
  }

  const input = (key: keyof typeof report) => ({
    maxLength: 500,
    value: report[key],
    onChange: (event: { target: { value: string } }) =>
      setReport({ ...report, [key]: event.target.value }),
  });
  return (
    <form
      className="frame"
      onSubmit={onSubmit(async () =>
        update(await api.post<Workspace>(`/teams/${space.project.id}/check-ins`, report)),
      )}
    >
      <div className="box stack" style={{ border: 0 }}>
        <div className="stack tight">
          <h2>Your update for this week</h2>
          <p className="soft">One line each.</p>
        </div>
        <div className="cards">
          <Field label="What did you get done?" required {...input('done')} />
          <Field label="What’s next?" required {...input('next_up')} />
          <Field label="Anything in your way? (optional)" {...input('blocker')} />
        </div>
        <FormError>{error}</FormError>
        <div>
          <button className="button" disabled={isBusy}>
            Send update
          </button>
        </div>
      </div>
    </form>
  );
}
