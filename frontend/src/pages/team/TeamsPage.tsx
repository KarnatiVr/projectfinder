import { Link } from 'react-router';
import type { TeamCard } from '@/api/types';
import { Avatar } from '@/components/Avatar';
import { PageTitle } from '@/components/PageTitle';
import { Empty, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';

export function TeamsPage() {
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
      <h1>Your teams</h1>
      {!teams.length && (
        <Empty title="You’re not on a team yet">
          <p>Ask to join a project that matches you. Beginners are welcome on beginner projects.</p>
          <div>
            <Link className="button" to="/feed">
              See projects for you
            </Link>
          </div>
        </Empty>
      )}
      {group(
        'Building now',
        teams.filter((team) => team.status === 'open'),
      )}
      {group(
        'Finished',
        teams.filter((team) => team.status === 'finished'),
      )}
    </main>
  );
}
