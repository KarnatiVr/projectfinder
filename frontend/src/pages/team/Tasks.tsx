import { useState } from 'react';
import { api } from '@/api/client';
import type { Stage, Task, Workspace } from '@/api/types';
import { Field, Select } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { count } from '@/lib/format';
import styles from './Team.module.css';
import type { TeamProps } from './TeamPage';

const STAGES = [
  { value: 'todo', label: 'To do' },
  { value: 'doing', label: 'Doing' },
  { value: 'done', label: 'Done' },
];

/** The timeline: tasks grouped by the week they belong to. */
export function Tasks({ space, update }: TeamProps) {
  const { project, tasks } = space;
  const path = `/teams/${project.id}/tasks`;
  const isOpen = project.status === 'open';
  const { run, error } = useSubmit();
  const weeks = [...new Set(tasks.map((task) => task.week))].sort((a, b) => a - b);
  const done = tasks.filter((task) => task.stage === 'done').length;
  const nameOf = (task: Task) =>
    space.members.find((member) => member.person.id === task.assignee_id)?.person.name;

  return (
    <section className="stack">
      <div className="row spread">
        <h2>Timeline</h2>
        {!!tasks.length && (
          <span className="soft">
            {done} of {count(tasks.length, 'task')} done
          </span>
        )}
      </div>
      <FormError>{error}</FormError>
      {!tasks.length && isOpen && (
        <p>Plan the first week: add the smallest thing each person can finish.</p>
      )}
      {weeks.map((week) => (
        <div key={week} className={styles.week}>
          <h3>
            Week {week}
            {isOpen && week === space.week && <span className="tag violet">Now</span>}
          </h3>
          <ul className="list">
            {tasks
              .filter((task) => task.week === week)
              .map((task) => (
                <li key={task.id} className={styles.task}>
                  <span className={task.stage === 'done' ? 'soft' : ''}>
                    {task.title}
                    <br />
                    <span className="soft small">{nameOf(task) ?? 'Anyone'}</span>
                  </span>
                  {isOpen ? (
                    <span className="row" style={{ flexWrap: 'nowrap' }}>
                      <select
                        className="input"
                        aria-label={`Stage of ${task.title}`}
                        value={task.stage}
                        onChange={(event) =>
                          void run(async () =>
                            update(
                              await api.patch<Workspace>(`${path}/${task.id}`, {
                                stage: event.target.value as Stage,
                              }),
                            ),
                          )
                        }
                      >
                        {STAGES.map((stage) => (
                          <option key={stage.value} value={stage.value}>
                            {stage.label}
                          </option>
                        ))}
                      </select>
                      <button
                        className="text-button"
                        aria-label={`Remove ${task.title}`}
                        onClick={() =>
                          void run(async () =>
                            update(await api.delete<Workspace>(`${path}/${task.id}`)),
                          )
                        }
                      >
                        Remove
                      </button>
                    </span>
                  ) : (
                    <span className="tag">
                      {STAGES.find((stage) => stage.value === task.stage)?.label}
                    </span>
                  )}
                </li>
              ))}
          </ul>
        </div>
      ))}
      {isOpen && <AddTask space={space} update={update} />}
    </section>
  );
}

function AddTask({ space, update }: TeamProps) {
  const { project, members } = space;
  const [title, setTitle] = useState('');
  const [week, setWeek] = useState(space.week);
  const [assignee, setAssignee] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();
  return (
    <form
      className={styles.addTask}
      onSubmit={onSubmit(async () => {
        const task = { title, week, assignee_id: assignee || null };
        update(await api.post<Workspace>(`/teams/${project.id}/tasks`, task));
        setTitle('');
      })}
    >
      <Field
        label="New task"
        required
        maxLength={200}
        value={title}
        onChange={(event) => setTitle(event.target.value)}
      />
      <Select
        label="Week"
        options={Array.from({ length: project.weeks }, (_, index) => String(index + 1))}
        value={week}
        onChange={(event) => setWeek(Number(event.target.value))}
      />
      <Select
        label="Who"
        empty="Anyone"
        options={members.map(({ person }) => ({ value: person.id, label: person.name }))}
        value={assignee}
        onChange={(event) => setAssignee(event.target.value)}
      />
      <button className="button" disabled={isBusy}>
        Add task
      </button>
      <FormError>{error}</FormError>
    </form>
  );
}
