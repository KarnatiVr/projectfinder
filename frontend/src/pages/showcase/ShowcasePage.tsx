import { Link, useSearchParams } from 'react-router';
import type { ShowcaseCard as Card } from '@/api/types';
import { useCatalog } from '@/auth/AuthContext';
import { Select } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { ProjectLinks, Rank, RANK_MEANS } from '@/components/Rank';
import { Empty, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { list, shortDate } from '@/lib/format';

export function ShowcasePage() {
  const { topics, ranks } = useCatalog();
  const [params, setParams] = useSearchParams();
  const query = new URLSearchParams(
    [...params].filter(([key, value]) => ['topic', 'rank'].includes(key) && value),
  );
  const { data: projects, error, reload } = useLoad<Card[]>(`/showcase?${query}`);

  const filter = (key: string) => ({
    empty: 'All',
    value: params.get(key) ?? '',
    onChange: (event: { target: { value: string } }) => {
      const next = new URLSearchParams(query);
      if (event.target.value) next.set(key, event.target.value);
      else next.delete(key);
      setParams(next, { replace: true, preventScrollReset: true });
    },
  });
  const groups = topics
    .map((topic) => ({ topic, cards: projects?.filter((card) => card.topic === topic) ?? [] }))
    .filter(({ cards }) => cards.length);

  return (
    <main className="wrap page stack loose">
      <PageTitle>Showcase</PageTitle>
      <div className="stack tight">
        <h1>Built by our teams</h1>
        <p className="soft lead">
          Every project here is online, and a mentor from outside the team tested it.
        </p>
      </div>
      <div className="cards">
        <Select label="Topic" options={topics} {...filter('topic')} />
        <Select
          label="Rank"
          options={[...ranks].reverse().map((rank) => ({
            value: rank,
            label: `${rank}: ${RANK_MEANS[rank] ?? ''}`,
          }))}
          {...filter('rank')}
        />
      </div>
      {error && !projects ? (
        <Problem message={error.message} retry={reload} />
      ) : !projects ? (
        <Loading />
      ) : groups.length ? (
        groups.map(({ topic, cards }) => (
          <section key={topic} className="stack">
            <h2>{topic}</h2>
            <div className="cards">
              {cards.map((card) => (
                <ShowcaseCard key={card.id} card={card} />
              ))}
            </div>
          </section>
        ))
      ) : (
        <Empty title={query.size ? 'Nothing here yet' : 'The first teams are still building'}>
          <p>Finished projects appear here once a mentor approves them.</p>
          <div>
            <Link className="button" to="/projects">
              See open projects
            </Link>
          </div>
        </Empty>
      )}
    </main>
  );
}

export function ShowcaseCard({ card }: { card: Card }) {
  return (
    <article className="box stack" style={{ gap: 10 }}>
      <div className="row spread">
        <Rank rank={card.rank} />
        <span className="soft small">{shortDate(card.finished_at)}</span>
      </div>
      <h3>
        <Link to={`/projects/${card.id}`}>{card.title}</Link>
      </h3>
      <p className="soft">{card.summary}</p>
      <p className="small">
        By {list(card.team.map((person) => person.name))}
        <span className="soft">, mentored by {card.mentor.name}</span>
      </p>
      <ProjectLinks liveUrl={card.live_url} repoUrl={card.repo_url} />
    </article>
  );
}
