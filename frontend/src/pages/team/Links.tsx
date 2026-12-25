import { useState } from 'react';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { Field } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import type { TeamProps } from './TeamPage';

export function Links({ space, update }: TeamProps) {
  const path = `/teams/${space.project.id}/links`;
  const isOpen = space.project.status === 'open';
  const [link, setLink] = useState({ label: '', url: '' });
  const { run, onSubmit, isBusy, error } = useSubmit();
  if (!isOpen && !space.links.length) return null;
  return (
    <section className="stack">
      <h2>Links</h2>
      {space.links.length ? (
        <ul className="list">
          {space.links.map(({ id, label, url }) => (
            <li key={id} className="row spread">
              <a href={url} target="_blank" rel="noopener noreferrer nofollow">
                {label}
              </a>
              {isOpen && (
                <button
                  className="text-button"
                  aria-label={`Remove ${label}`}
                  onClick={() =>
                    void run(async () => update(await api.delete<Workspace>(`${path}/${id}`)))
                  }
                >
                  Remove
                </button>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="soft">Keep designs, notes and the call link here.</p>
      )}
      {isOpen && (
        <form
          className="stack"
          noValidate
          onSubmit={onSubmit(async () => {
            if (!link.label.trim()) throw new Error('Give the link a name.');
            update(await api.post<Workspace>(path, link));
            setLink({ label: '', url: '' });
          })}
        >
          <Field
            label="Name"
            placeholder="Team call"
            maxLength={60}
            value={link.label}
            onChange={(event) => setLink({ ...link, label: event.target.value })}
          />
          <Field
            label="Address"
            inputMode="url"
            placeholder="meet.google.com/abc-defg-hij"
            maxLength={300}
            value={link.url}
            onChange={(event) => setLink({ ...link, url: event.target.value })}
          />
          <FormError>{error}</FormError>
          <div>
            <button className="button quiet" disabled={isBusy}>
              Add link
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
