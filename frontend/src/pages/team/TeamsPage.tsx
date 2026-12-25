import { Link } from 'react-router';
import type { TeamCard } from '@/api/types';
import { useMe } from '@/auth/AuthContext';
import { Avatar } from '@/components/Avatar';
import { PageTitle } from '@/components/PageTitle';
import { Empty, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';

export function TeamsPage() {
  const me = useMe();
  const { data: teams, error, reload } = useLoad<TeamCard[]>('/teams');
  if (error && !teams) return <Problem message={error.message} retry={reload} />;
  if (!teams) return <Loading />;

  const group = (title: string, cards: TeamCard[]) =>
    !!cards.length && (
      <section className="stack">
        <h2>{title}</h2>
        <div className="cards">
          {cards.map((team) => (
            <article key={team.id} className="box stack">
              <div className="stack tight">
                <h3>
                  <Link to={`/team/${team.id}`}>{team.title}</Link>
                </h3>
                <p className="soft small">You: {team.role}</p>
              </div>
              <div className="row spread">
                <div className="row" style={{ gap: 4 }}>
                  {team.team.map((person) => (
                    <Avatar key={person.id} person={person} />
                  ))}
                  <span className="visually-hidden">
                    {team.team.map((person) => person.name).join(', ')}
                  </span>
                </div>
                {team.needs_check_in && <span className="tag violet">Update due this week</span>}
              </div>
            </article>
          ))}
        </div>
      </section>
    );

  return (
    <main className="wrap page stack loose">
      <PageTitle>Your teams</PageTitle>
      <div className="row spread">
        <h1>Your teams</h1>
        {me.is_mentor && !!teams.length && (
          <Link className="button" to="/projects/new">
            Start a project
          </Link>
        )}
      </div>
      {!teams.length && (
        <Empty title="You’re not on a team yet">
          <p>
            {me.is_mentor
              ? 'Start a project, and people who match can ask to join.'
              : 'Ask to join a project that matches you. Beginners are welcome on beginner projects.'}
          </p>
          <div>
            <Link className="button" to={me.is_mentor ? '/projects/new' : '/feed'}>
              {me.is_mentor ? 'Start a project' : 'See projects for you'}
            </Link>
          </div>
        </Empty>
      )}
      {group(
        'Building now',
        teams.filter((team) => team.status !== 'finished'),
      )}
      {group(
        'Finished',
        teams.filter((team) => team.status === 'finished'),
      )}
    </main>
  );
}
