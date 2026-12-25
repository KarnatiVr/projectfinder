import { Link } from 'react-router';
import { api } from '@/api/client';
import type { Member, Workspace } from '@/api/types';
import { PersonLink } from '@/components/Avatar';
import { ConfirmButton } from '@/components/ConfirmButton';
import { ago, count, dayNames, daysLeft } from '@/lib/format';
import type { TeamProps } from './TeamPage';

export function Members({ space, update }: TeamProps) {
  const { project, members, is_owner: isOwner } = space;
  return (
    <section className="stack">
      <h2>Team</h2>
      {members.length > 1 && (
        <p className="soft">
          {space.shared_days.length
            ? `Everyone is free ${dayNames(space.shared_days)}.`
            : 'No day suits everyone, so agree on one in the messages.'}
        </p>
      )}
      <ul className="list">
        {members.map((member) => (
          <li key={member.id} className="stack tight">
            <div className="row spread">
              <PersonLink person={member.person} />
              <span className="soft small">{member.role}</span>
            </div>
            <div className="row">
              {!member.is_owner && !!space.activity.by_person[member.person.id] && (
                <span className="tag good">
                  {count(space.activity.by_person[member.person.id] ?? 0, 'commit')} in 14 days
                </span>
              )}
              {member.trial_ends_at && (
                <span className="tag">
                  Trial, {count(daysLeft(member.trial_ends_at), 'day')} left
                </span>
              )}
              {member.is_quiet && <span className="tag bad">Missed two updates</span>}
            </div>
            <LastCheckIn member={member} />
            {isOwner && !member.is_owner && (member.trial_ends_at || member.is_quiet) && (
              <div>
                <ConfirmButton
                  label={member.trial_ends_at ? 'End their trial' : 'Reopen this role'}
                  title={`Take ${member.person.name} off the team?`}
                  action={async () =>
                    update(
                      await api.post<Workspace>(
                        `/teams/${project.id}/members/${member.id}/reopen-role`,
                      ),
                    )
                  }
                >
                  <p>
                    {member.trial_ends_at
                      ? 'It’s still their trial week, so nothing shows on their profile. The role opens up again.'
                      : 'They missed two weekly updates in a row, so their profile will show one project left midway. The role opens up again.'}
                  </p>
                </ConfirmButton>
              </div>
            )}
          </li>
        ))}
        {project.open_roles.map((role) => (
          <li key={role.id} className="row spread">
            <span>{role.name}</span>
            <span className="tag violet">Open</span>
          </li>
        ))}
      </ul>
      {isOwner && !!project.open_roles.length && <Link to="/requests">See who asked to join</Link>}
    </section>
  );
}

function LastCheckIn({ member: { last_check_in: last } }: { member: Member }) {
  if (!last) return <p className="soft small">No weekly update yet</p>;
  return (
    <div className="small">
      <p>
        <span className="soft">Done:</span> {last.done}
      </p>
      <p>
        <span className="soft">Next:</span> {last.next_up}
      </p>
      {last.blocker && (
        <p className="bad">
          <span>In the way:</span> {last.blocker}
        </p>
      )}
      <p className="soft">{ago(last.created_at)}</p>
    </div>
  );
}
