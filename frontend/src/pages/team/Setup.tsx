import { useState } from 'react';
import { api } from '@/api/client';
import type { SetupStep, Workspace } from '@/api/types';
import { Field } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { GUIDES } from './setupGuide';
import styles from './Setup.module.css';
import type { TeamProps } from './TeamPage';

/** The checklist. The first unfinished step is open, and any other can be opened too. */
export function Setup({ space, update }: TeamProps) {
  const done = space.setup.filter((step) => step.is_done).length;
  const next = space.setup.find((step) => !step.is_done)?.key;
  const [open, setOpen] = useState<string>();
  const shown = open ?? next;
  return (
    <section className="stack">
      <div className="row spread">
        <h2>Set up the project like a company does</h2>
        <span className={styles.count}>
          {done} of {space.setup.length} done
        </span>
      </div>
      <p className="soft">
        {space.is_owner
          ? 'The team does this without a template, because that’s where the experience comes from. Help when they’re stuck.'
          : 'You build this yourselves, one step at a time. There’s no template, because doing it is the experience. We check each step with you.'}
      </p>
      <ol className={styles.steps}>
        {space.setup.map((step, index) => (
          <li key={step.key} className={step.is_done ? styles.done : ''}>
            <button
              className={styles.head}
              aria-expanded={shown === step.key}
              onClick={() => setOpen(shown === step.key ? '' : step.key)}
            >
              <span className={styles.mark} aria-hidden>
                {step.is_done ? '✓' : index + 1}
              </span>
              <span>
                <strong>{step.name}</strong>
                <span className="soft small">
                  {step.is_skipped
                    ? 'Not needed for this project'
                    : step.is_done
                      ? `Done${step.done_by ? ` by ${step.done_by.name}` : ''}`
                      : ''}
                </span>
              </span>
            </button>
            {shown === step.key && (
              <Step step={step} space={space} update={update} onDone={() => setOpen(undefined)} />
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

function Step({
  step,
  space,
  update,
  onDone,
}: TeamProps & { step: SetupStep; onDone: () => void }) {
  const guide = GUIDES[step.key];
  const [url, setUrl] = useState(step.url);
  const { run, onSubmit, isBusy, error } = useSubmit();
  const canDo = !space.is_owner && space.project.status === 'open';

  async function finish(skip: boolean) {
    const path = `/teams/${space.project.id}/setup/${step.key}`;
    update(await api.put<Workspace>(path, skip ? { skip } : { url }));
    onDone();
  }

  return (
    <div className={`stack ${styles.body}`}>
      <p>{guide?.why}</p>
      <ul className={styles.how}>
        {guide?.how.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      {guide?.stuck && <p className="notice small">{guide.stuck}</p>}
      <div className="row" style={{ gap: 20 }}>
        {guide?.docs && (
          <a href={guide.docs[1]} target="_blank" rel="noopener noreferrer">
            {guide.docs[0]}
          </a>
        )}
        {step.url && (
          <a href={step.url} target="_blank" rel="noopener noreferrer nofollow">
            Open what you connected
          </a>
        )}
      </div>
      {canDo && (
        <form className="stack" noValidate onSubmit={onSubmit(() => finish(false))}>
          {step.needs_link && (
            <Field
              label={guide?.linkLabel ?? 'Link'}
              placeholder={guide?.linkExample}
              inputMode="url"
              maxLength={300}
              value={url}
              onChange={(event) => setUrl(event.target.value)}
            />
          )}
          <FormError>{error}</FormError>
          <div className="row">
            <button className="button" disabled={isBusy}>
              {isBusy ? 'Checking…' : LABELS[step.key]}
            </button>
            {step.can_skip && !step.is_done && (
              <button
                type="button"
                className="button quiet"
                disabled={isBusy}
                onClick={() => void run(() => finish(true))}
              >
                We don’t need one
              </button>
            )}
          </div>
        </form>
      )}
    </div>
  );
}

const LABELS: Record<string, string> = {
  repo: 'Connect repository',
  local: 'Everyone has it running',
  protect: 'It’s protected',
  pipeline: 'Check our pipeline',
  scan: 'Check our scan',
  database: 'It’s set up',
  live: 'Check our site',
};
