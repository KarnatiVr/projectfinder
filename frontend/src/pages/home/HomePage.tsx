import { Link } from 'react-router';
import type { Project } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { ExampleRecord } from '@/components/ExampleRecord';
import { ProjectCard } from '@/components/ProjectCard';
import { useLoad } from '@/hooks/useLoad';
import styles from './HomePage.module.css';
import { MatchDemo } from './MatchDemo';

const STEPS = [
  [
    'First week: try the team',
    'See if you work well together. You can leave this week and nothing shows on your profile.',
  ],
  [
    'Every week: a short update',
    'Write what you did and what’s next. If someone misses two updates in a row, their place can go to someone else.',
  ],
  [
    'At the end: your teammates confirm your work',
    'You write what you built, and the people you built it with confirm it.',
  ],
  [
    'After: proof you can share',
    'Your finished work stays on a public profile. Send the link with any job application.',
  ],
];

export function HomePage() {
  const { me } = useAuth();
  const { data: projects } = useLoad<Project[]>('/projects');
  return (
    <main>
      <title>Karma Sphere: join a team and build a real project</title>
      <section className={`wrap ${styles.hero}`}>
        <h1 className={styles.headline}>Join a team and build a real project</h1>
        <div className="stack" style={{ gap: 24 }}>
          <p className="soft lead">
            We match you with small project teams by your skills and free time. Finish the project
            together, and your teammates confirm your work on a public profile. Free, and beginners
            are welcome.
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
          <h2 className={styles.heading}>What happens after you join</h2>
          <p className="soft">
            Every project has a small team, an end date and a clear goal, so it’s easier to finish.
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
              Your profile lists every project you finished, what you did on it, and who confirmed
              it. It also shows projects you left midway, so people can trust it.
            </p>
          </div>
          <ExampleRecord />
        </div>
      </section>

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
          <p className="lead">There are no open projects right now. Yours could be the first.</p>
        )}
        <div className="row spread box">
          <div className="stack tight">
            <h3>Have an idea of your own?</h3>
            <p className="soft">
              Post it, say who you need, and choose from the people who ask to join.
            </p>
          </div>
          <Link className="button quiet" to="/projects/new">
            Start a project
          </Link>
        </div>
      </section>
    </main>
  );
}
