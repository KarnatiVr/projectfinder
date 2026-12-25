import { useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import type { Project } from '@/api/types';
import { useCatalog } from '@/auth/AuthContext';
import { Field, Select } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { ProjectCard } from '@/components/ProjectCard';
import { Empty, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { count } from '@/lib/format';
import styles from './SearchPage.module.css';

const HOURS = [5, 10, 15, 20].map((hours) => ({ value: String(hours), label: `Up to ${hours}` }));
const FILTERS = ['text', 'role', 'topic', 'level', 'language', 'max_hours'];

/** The filters live in the address, so a search can be shared and the back button works. */
export function SearchPage() {
  const catalog = useCatalog();
  const [params, setParams] = useSearchParams();
  const [text, setText] = useState(params.get('text') ?? '');
  const query = new URLSearchParams(
    [...params].filter(([key, value]) => FILTERS.includes(key) && value),
  );
  const { data: projects, error, reload } = useLoad<Project[]>(`/projects?${query}`);

  function change(key: string, value: string) {
    const next = new URLSearchParams(query);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true, preventScrollReset: true });
  }
  const filter = (key: string) => ({
    empty: 'Any',
    value: params.get(key) ?? '',
    onChange: (event: { target: { value: string } }) => change(key, event.target.value),
  });

  return (
    <main className="wrap page stack loose">
      <PageTitle>Search projects</PageTitle>
      <h1>Search projects</h1>
      <div className="stack">
        <form
          className={styles.search}
          role="search"
          onSubmit={(event) => {
            event.preventDefault();
            change('text', text.trim());
          }}
        >
          <Field
            label="Idea, skill or word"
            type="search"
            placeholder="maps, Python, chatbot…"
            maxLength={100}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
          <button className="button">Search</button>
        </form>
        <div className={styles.filters}>
          <Select label="Role" options={catalog.roles} {...filter('role')} />
          <Select label="Topic" options={catalog.topics} {...filter('topic')} />
          <Select label="Level" options={catalog.levels} {...filter('level')} />
          <Select label="Language" options={catalog.languages} {...filter('language')} />
          <Select label="Hours a week" options={HOURS} {...filter('max_hours')} />
        </div>
      </div>
      {error && !projects ? (
        <Problem message={error.message} retry={reload} />
      ) : !projects ? (
        <Loading />
      ) : projects.length ? (
        <div className="stack">
          <p className="soft" role="status">
            {count(projects.length, 'open project')}
          </p>
          <div className="cards">
            {projects.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        </div>
      ) : (
        <Empty title={query.size ? 'Nothing matches that' : 'No open projects yet'}>
          <p>
            {query.size
              ? 'Try fewer filters, or start the project you were looking for.'
              : 'Be the first. People who match will see yours on their Matches page.'}
          </p>
          <div className="row">
            <Link className="button" to="/projects/new">
              Start a project
            </Link>
            {!!query.size && (
              <button
                className="button quiet"
                onClick={() => {
                  setText('');
                  setParams({}, { replace: true });
                }}
              >
                Clear the search
              </button>
            )}
          </div>
        </Empty>
      )}
    </main>
  );
}
