import { useState } from 'react';
import { Link } from 'react-router';
import { api } from '@/api/client';
import type { Member, Workspace } from '@/api/types';
import { useMe } from '@/auth/AuthContext';
import { PersonLink } from '@/components/Avatar';
import { TextArea } from '@/components/Fields';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { list } from '@/lib/format';
import type { TeamProps } from './TeamPage';

/** After finishing: everyone writes their part, and teammates confirm it. */
export function Credits({ space, update }: TeamProps) {
  const mine = space.members.find((member) => member.is_me);
  return (
    <section className="frame">
      <div className="box stack loose" style={{ border: 0 }}>
        <div className="stack tight">
          <h2>You finished it. Who did what?</h2>
          <p className="soft">Your part goes on your profile once one teammate confirms it.</p>
        </div>
        {mine && !mine.is_owner && <MyCredit mine={mine} space={space} update={update} />}
        <ul className="list">
          {space.members
            .filter((member) => !member.is_me && !member.is_owner)
            .map((member) => (
              <Teammate key={member.id} member={member} space={space} update={update} />
            ))}
        </ul>
      </div>
    </section>
  );
}

function MyCredit({ mine, space, update }: TeamProps & { mine: Member }) {
  const me = useMe();
  const [credit, setCredit] = useState(mine.credit);
  const [isEditing, setIsEditing] = useState(!mine.credit);
  const { onSubmit, isBusy, error } = useSubmit();

  if (!isEditing) {
    return (
      <div className="stack tight">
        <h3>Your part</h3>
        <p>{mine.credit}</p>
        {mine.confirmed_by.length ? (
          <p className="good">
            Confirmed by {list(mine.confirmed_by.map((person) => person.name))}.{' '}
            <Link to={`/people/${me.id}`}>See it on your profile</Link>
          </p>
        ) : (
          <p className="soft">Waiting for a teammate to confirm it.</p>
        )}
        <div>
          <button className="text-button" onClick={() => setIsEditing(true)}>
            Change
          </button>
        </div>
      </div>
    );
  }
  return (
    <form
      className="stack"
      onSubmit={onSubmit(async () => {
        update(await api.put<Workspace>(`/teams/${space.project.id}/credit`, { credit }));
        setIsEditing(false);
      })}
    >
      <TextArea
        label="Your part"
        hint={`What you built as ${mine.role}. Be specific: this is what someone hiring will read.`}
        required
        maxLength={400}
        value={credit}
        onChange={(event) => setCredit(event.target.value)}
      />
      {!!mine.confirmed_by.length && (
        <p className="soft small">If you change it, teammates confirm it again.</p>
      )}
      <FormError>{error}</FormError>
      <div>
        <button className="button" disabled={isBusy}>
          Save
        </button>
      </div>
    </form>
  );
}

function Teammate({ member, space, update }: TeamProps & { member: Member }) {
  const me = useMe();
  const { run, isBusy, error } = useSubmit();
  const isConfirmed = member.confirmed_by.some((person) => person.id === me.id);
  return (
    <li className="stack tight">
      <div className="row spread">
        <PersonLink person={member.person} />
        <span className="soft small">{member.role}</span>
      </div>
      {member.credit ? (
        <>
          <p>{member.credit}</p>
          {isConfirmed ? (
            <p className="good">You confirmed this</p>
          ) : (
            <div>
              <button
                className="button quiet"
                disabled={isBusy}
                onClick={() =>
                  void run(async () =>
                    update(
                      await api.post<Workspace>(
                        `/teams/${space.project.id}/members/${member.id}/confirm`,
                      ),
                    ),
                  )
                }
              >
                Yes, they did this
              </button>
            </div>
          )}
        </>
      ) : (
        <p className="soft">Hasn’t written their part yet</p>
      )}
      <FormError>{error}</FormError>
    </li>
  );
}
