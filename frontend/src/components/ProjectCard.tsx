import { Link } from 'react-router';
import type { Project } from '@/api/types';
import { count, list } from '@/lib/format';
import { FitScore } from './FitReasons';
import styles from './ProjectCard.module.css';

interface Props {
  project: Project;
  /** In a feed, people can put a project aside for later or say it isn't for them. */
  onSave?: (project: Project) => void;
  onHide?: (project: Project) => void;
}

export function ProjectCard({ project, onSave, onHide }: Props) {
  const gap = project.fit?.reasons.find((reason) => !reason.is_met && reason.key !== 'interest');
  return (
    <article className={`box ${styles.card}`}>
      <div className="row spread">
        <span className="soft small">{project.topic}</span>
        {project.fit && <FitScore fit={project.fit} />}
      </div>
      <h3>
        <Link className={styles.title} to={`/projects/${project.id}`}>
          {project.title}
        </Link>
      </h3>
      <p className={`soft ${styles.summary}`}>{project.summary}</p>
      <p>
        Needs <strong>{list(project.open_roles.map((role) => role.name))}</strong>
      </p>
      <p className="soft small">
        {project.level}, {count(project.hours_per_week, 'hour')} a week for{' '}
        {count(project.weeks, 'week')}
      </p>
      {gap && <p className="small bad">{gap.text}</p>}
      {onSave && onHide && (
        <div className={`row ${styles.actions}`}>
          <button
            className="text-button"
            aria-pressed={project.is_saved}
            onClick={() => onSave(project)}
          >
            {project.is_saved ? 'Saved' : 'Save'}
          </button>
          <button className="text-button" onClick={() => onHide(project)}>
            Not for me
          </button>
        </div>
      )}
    </article>
  );
}
