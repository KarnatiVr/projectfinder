import { useEffect, useRef, useState } from 'react';
import { api } from '@/api/client';
import type { Workspace } from '@/api/types';
import { Avatar } from '@/components/Avatar';
import { TextArea } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { ago } from '@/lib/format';
import styles from './Team.module.css';
import type { TeamProps } from './TeamPage';

export function Messages({ space, update }: TeamProps) {
  const { project, messages } = space;
  const [text, setText] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();
  const box = useRef<HTMLDivElement>(null);
  const newest = messages.at(-1)?.id;

  useEffect(() => {
    if (box.current) box.current.scrollTop = box.current.scrollHeight;
  }, [newest]);

  return (
    <section className="stack">
      <h2>Messages</h2>
      {messages.length ? (
        <div className={styles.messages} ref={box} tabIndex={0} role="log" aria-label="Messages">
          {messages.map((message) => (
            <div key={message.id} className={styles.message}>
              <Avatar person={message.person} />
              <div>
                <strong>{message.person.name}</strong>{' '}
                <span className="soft small">{ago(message.created_at)}</span>
                <p className="keep-lines">{message.text}</p>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="soft">
          Say hello, and agree on when to talk. A Google Meet link works well for calls.
        </p>
      )}
      <form
        className="stack"
        onSubmit={onSubmit(async () => {
          update(await api.post<Workspace>(`/teams/${project.id}/messages`, { text }));
          setText('');
        })}
      >
        <TextArea
          label="New message"
          required
          maxLength={2000}
          value={text}
          onChange={(event) => setText(event.target.value)}
          style={{ minHeight: 76 }}
        />
        <FormError>{error}</FormError>
        <div>
          <button className="button" disabled={isBusy}>
            Send
          </button>
        </div>
      </form>
    </section>
  );
}
