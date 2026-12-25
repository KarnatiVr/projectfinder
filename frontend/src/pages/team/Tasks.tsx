import { useState } from 'react';
import { api } from '@/api/client';
import type { Task, Workspace } from '@/api/types';
import { useMe } from '@/auth/AuthContext';
import { ConfirmButton } from '@/components/ConfirmButton';
import { Dialog } from '@/components/Dialog';
import { Field, Select, TextArea } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import styles from './Tasks.module.css';
import type { TeamProps } from './TeamPage';

/** The mentor writes tasks. The team picks them up and finishes each with a commit. */
export function Tasks({ space, update }: TeamProps) {
  const { project, tasks, is_owner: isMentor } = space;
  const isOpen = project.status === 'open';
  const [isAdding, setIsAdding] = useState(false);
  const weeks = [...new Set(tasks.map((task) => task.week))].sort((a, b) => a - b);
  const done = tasks.filter((task) => task.stage === 'done').length;

  return (
    <section className="stack">
      <div className="row spread">
        <h2>Tasks</h2>
        {!!tasks.length && (
          <span className={styles.count}>
            {done} of {tasks.length} done
          </span>
        )}
      </div>
      {isMentor && isOpen && (
        <div>
          <button className="button" onClick={() => setIsAdding(true)}>
            Add a task
          </button>
        </div>
      )}
      {!tasks.length && (
        <p className="soft">
          {isMentor
            ? 'Break the requirements into tasks one person can finish in a few evenings. Say what “finished” looks like.'
            : 'Your mentor will add tasks here. Start with the setup in the meantime.'}
        </p>
      )}
      {!!tasks.length && !isMentor && isOpen && (
        <p className="soft">
          Pick up a task, build it on a branch, and get it merged. Then finish it here with the
          commit ID.
        </p>
      )}
      {weeks.map((week) => (
        <div key={week} className="stack" style={{ gap: 12 }}>
          <h3 className="row">
            Week {week}
            {isOpen && week === space.week && <span className="tag violet">Now</span>}
          </h3>
          {tasks
            .filter((task) => task.week === week)
            .map((task) => (
              <TaskCard key={task.id} task={task} space={space} update={update} />
            ))}
        </div>
      ))}
      {isAdding && <TaskForm space={space} update={update} onClose={() => setIsAdding(false)} />}
    </section>
  );
}

const STAGES = { todo: 'Not started', doing: 'In progress', done: 'Finished' };

function TaskCard({ task, space, update }: TeamProps & { task: Task }) {
  const me = useMe();
  const { is_owner: isMentor, project } = space;
  const path = `/teams/${project.id}/tasks/${task.id}`;
  const [dialog, setDialog] = useState<'edit' | 'finish' | 'back'>();
  const { run, isBusy, error } = useSubmit();
  const isOpen = project.status === 'open';
  const isMine = task.assignee_id === me.id;
  const who = space.members.find((member) => member.person.id === task.assignee_id)?.person.name;
  const send = (action: string) =>
    void run(async () => update(await api.post<Workspace>(`${path}/${action}`)));
  const close = () => setDialog(undefined);

  return (
    <article className={`box ${styles.task} ${task.stage === 'done' ? styles.done : ''}`}>
      <div className="stack tight">
        <h4>{task.title}</h4>
        {task.details && <p className="soft keep-lines">{task.details}</p>}
        <p className="small">
          <span className={task.stage === 'done' ? 'good' : ''}>{STAGES[task.stage]}</span>
          <span className="soft">
            {who
              ? `, ${isMine ? 'you' : who}`
              : task.stage === 'todo'
                ? ', anyone can take it'
                : ''}
          </span>
        </p>
        {task.commit_sha && (
          <p className="small">
            <a href={task.commit_url} target="_blank" rel="noopener noreferrer nofollow">
              See the commit <span className={styles.sha}>{task.commit_sha.slice(0, 7)}</span>
            </a>
          </p>
        )}
        {task.commit_author && (
          <p className="small bad">This commit was made by {task.commit_author} on GitHub.</p>
        )}
        {task.sent_back && (
          <p className="notice bad small">
            <strong>Sent back:</strong> {task.sent_back}
          </p>
        )}
        <FormError>{error}</FormError>
      </div>
      {isOpen && (
        <div className={`row ${styles.actions}`}>
          {!isMentor && task.stage === 'todo' && (!task.assignee_id || isMine) && (
            <button className="button" disabled={isBusy} onClick={() => send('pick-up')}>
              Pick up
            </button>
          )}
          {isMine && task.stage === 'doing' && (
            <>
              <button className="button" onClick={() => setDialog('finish')}>
                Finish
              </button>
              <button className="text-button" disabled={isBusy} onClick={() => send('put-back')}>
                Put back
              </button>
            </>
          )}
          {isMentor && task.stage !== 'done' && (
            <button className="button quiet" onClick={() => setDialog('edit')}>
              Edit
            </button>
          )}
          {isMentor && task.stage === 'done' && (
            <button className="button quiet" onClick={() => setDialog('back')}>
              Send back
            </button>
          )}
          {isMentor && (
            <ConfirmButton
              label="Remove"
              title="Remove this task?"
              action={async () => update(await api.delete<Workspace>(path))}
            >
              <p>“{task.title}” disappears for the whole team.</p>
            </ConfirmButton>
          )}
        </div>
      )}
      {dialog === 'edit' && <TaskForm task={task} space={space} update={update} onClose={close} />}
      {dialog === 'finish' && (
        <OneAnswer
          title="Finish this task"
          text="Merge your pull request first. Then open the commit on GitHub’s main branch and copy its ID."
          label="Commit ID"
          hint="Such as a1b2c3d, or the link to the commit."
          button="Finish task"
          onClose={close}
          action={async (commit) => update(await api.post<Workspace>(`${path}/finish`, { commit }))}
        />
      )}
      {dialog === 'back' && (
        <OneAnswer
          title="Send this task back"
          text="Say what’s missing, so they know what to do next."
          label="What needs to change?"
          button="Send back"
          isLong
          onClose={close}
          action={async (note) => update(await api.post<Workspace>(`${path}/send-back`, { note }))}
        />
      )}
    </article>
  );
}

interface AnswerProps {
  title: string;
  text: string;
  label: string;
  hint?: string;
  button: string;
  isLong?: boolean;
  onClose: () => void;
  action: (answer: string) => Promise<unknown>;
}

function OneAnswer({ title, text, label, hint, button, isLong, onClose, action }: AnswerProps) {
  const [answer, setAnswer] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();
  const input = {
    label,
    hint,
    required: true,
    value: answer,
    onChange: (event: { target: { value: string } }) => setAnswer(event.target.value),
  };
  return (
    <Dialog title={title} onClose={onClose}>
      <form
        className="stack"
        onSubmit={onSubmit(async () => {
          await action(answer);
          onClose();
        })}
      >
        <p>{text}</p>
        {isLong ? <TextArea maxLength={400} {...input} /> : <Field maxLength={300} {...input} />}
        <FormError>{error}</FormError>
        <div className="row">
          <button className="button" disabled={isBusy}>
            {button}
          </button>
          <button type="button" className="button quiet" onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </Dialog>
  );
}

function TaskForm({
  task,
  space,
  update,
  onClose,
}: TeamProps & { task?: Task; onClose: () => void }) {
  const { project, members } = space;
  const [form, setForm] = useState({
    title: task?.title ?? '',
    details: task?.details ?? '',
    week: task?.week ?? space.week,
    assignee_id: task?.assignee_id ?? '',
  });
  const { onSubmit, isBusy, error } = useSubmit();
  const path = `/teams/${project.id}/tasks`;
  return (
    <Dialog title={task ? 'Edit task' : 'Add a task'} onClose={onClose}>
      <form
        className="stack"
        onSubmit={onSubmit(async () => {
          const body = { ...form, assignee_id: form.assignee_id || null };
          update(
            task
              ? await api.put<Workspace>(`${path}/${task.id}`, body)
              : await api.post<Workspace>(path, body),
          );
          onClose();
        })}
      >
        <Field
          label="Task"
          placeholder="Search by stop name"
          required
          maxLength={200}
          value={form.title}
          onChange={(event) => setForm({ ...form, title: event.target.value })}
        />
        <TextArea
          label="When is it finished?"
          hint="What has to work, and anything they should watch out for."
          maxLength={1000}
          value={form.details}
          onChange={(event) => setForm({ ...form, details: event.target.value })}
        />
        <Select
          label="Week"
          options={Array.from({ length: project.weeks }, (_, index) => String(index + 1))}
          value={form.week}
          onChange={(event) => setForm({ ...form, week: Number(event.target.value) })}
        />
        <Select
          label="Who"
          empty="Anyone can pick it up"
          options={members
            .filter((member) => !member.is_owner)
            .map(({ person }) => ({ value: person.id, label: person.name }))}
          value={form.assignee_id}
          onChange={(event) => setForm({ ...form, assignee_id: event.target.value })}
        />
        <FormError>{error}</FormError>
        <div className="row">
          <button className="button" disabled={isBusy}>
            {task ? 'Save task' : 'Add task'}
          </button>
          <button type="button" className="button quiet" onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </Dialog>
  );
}
