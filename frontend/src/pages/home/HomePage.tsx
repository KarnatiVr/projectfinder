import { Link } from 'react-router';
import type { Project, ShowcaseCard as Finished } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { ExampleRecord } from '@/components/ExampleRecord';
import { ProjectCard } from '@/components/ProjectCard';
import { ShowcaseCard } from '@/pages/showcase/ShowcasePage';
import { useLoad } from '@/hooks/useLoad';
import styles from './HomePage.module.css';
import { MatchDemo } from './MatchDemo';

const STEPS = [
  [
    'Join a team that matches you',
    'Try it for a week. If it isn’t right, leave, and nothing shows on your profile.',
  ],
  [
    'Set the project up yourselves',
    'A checklist guides your team through GitHub, automatic tests, code scanning, a database and putting it online.',
  ],
  [
    'Pick up tasks and build',
    'Your mentor says what has to work and writes the tasks. You finish each one with code a teammate approved.',
  ],
  [
    'Get it reviewed',
    'A mentor from outside your team tests every requirement. If something doesn’t work, you fix it.',
  ],
  [
    'Show it to anyone',
    'The finished project is online with its rank, and your part of it is on your public profile.',
  ],
];

export function HomePage() {
  const { me } = useAuth();
  const { data: projects } = useLoad<Project[]>('/projects');
  const { data: finished } = useLoad<Finished[]>('/showcase');
  return (
    <main>
      <title>Karma Sphere: join a team and build a real project</title>
      <section className={`wrap ${styles.hero}`}>
        <h1 className={styles.headline}>Join a team and build a real project</h1>
        <div className="stack" style={{ gap: 24 }}>
          <p className="soft lead">
            You get a small team that matches your skills and free time, and a mentor who leads it.
            You build with the tools companies use, and finish with a project people can open. Free,
            and beginners are welcome.
          </p>
          <div className="row">
            <Link className="button large" to={me ? '/feed' : '/signup'}>
              {me ? 'See your matches' : 'Find my team'}
            </Link>
            <Link className="button quiet large" to="/projects">
              See open projects
            </Link>
          </div>
        </div>
      </section>
      <div className="wrap">
        <MatchDemo />
      </div>

      <section className={`wrap ${styles.split}`}>
        <div className="stack">
          <h2 className={styles.heading}>From joining to finished</h2>
          <p className="soft">
            No videos to watch and no ready-made code to copy. You do the work, with someone to ask.
          </p>
        </div>
        <ol className={styles.steps}>
          {STEPS.map(([title, text]) => (
            <li key={title}>
              <h3>{title}</h3>
              <p className="soft">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className={styles.band}>
        <div className={`wrap ${styles.split}`}>
          <div className="stack">
            <h2 className={styles.heading}>Show what you built, not just what you studied</h2>
            <p className="soft lead">
              Your profile lists every project you finished, how good a mentor found it, and what
              you did on it. Hello-world pages don’t get through, so what’s there means something.
            </p>
          </div>
          <ExampleRecord />
        </div>
      </section>

      {!!finished?.length && (
        <section className={`wrap stack loose ${styles.section}`}>
          <div className="row spread">
            <h2 className={styles.heading}>Built by our teams</h2>
            <Link to="/showcase">See all finished projects</Link>
          </div>
          <div className="cards">
            {finished.slice(0, 3).map((card) => (
              <ShowcaseCard key={card.id} card={card} />
            ))}
          </div>
        </section>
      )}

      <section className={`wrap stack loose ${styles.section}`}>
        <div className="row spread">
          <h2 className={styles.heading}>Projects looking for people</h2>
          {!!projects?.length && <Link to="/projects">See all projects</Link>}
        </div>
        {projects?.length ? (
          <div className="cards">
            {projects.slice(0, 6).map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        ) : (
          <p className="lead">
            Mentors are preparing the first projects. Sign up, and you’ll see them as soon as one
            matches you.
          </p>
        )}
      </section>
    </main>
  );
}
