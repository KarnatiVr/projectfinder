import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { api } from '@/api/client';
import type { ProjectCreate, ProjectDetail, RoleInput } from '@/api/types';
import { useCatalog, useMe } from '@/auth/AuthContext';
import { asOptions, Chips } from '@/components/Chips';
import { Field, Select, TextArea } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { SkillSelect } from '@/components/SkillSelect';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { DAYS } from '@/lib/format';
import { AccountabilityCheck } from './AccountabilityCheck';

const MAX_ROLES = 6;
const NO_ROLE: RoleInput = { name: '', skills: [] };

export function NewProjectPage() {
  const me = useMe();
  if (!me.can_join) {
    return (
      <main className="wrap page narrow stack">
        <PageTitle>Start a project</PageTitle>
        <h1>One thing before you start</h1>
        <p>{me.join_problem}</p>
        <div>
          <Link className="button" to="/profile">
            Go to your profile
          </Link>
        </div>
      </main>
    );
  }
  return me.is_accountable ? <ProjectForm /> : <AccountabilityCheck />;
}

function ProjectForm() {
  const me = useMe();
  const catalog = useCatalog();
  const navigate = useNavigate();
  const { onSubmit, isBusy, error } = useSubmit();
  const [form, setForm] = useState<ProjectCreate>({
    title: '',
    summary: '',
    topic: '',
    level: me.level,
    weeks: 6,
    hours_per_week: Math.min(me.hours_per_week, 8),
    days: me.days,
    languages: me.languages,
    my_role: NO_ROLE,
    roles: [NO_ROLE],
  });
  const change = (changes: Partial<ProjectCreate>) => setForm({ ...form, ...changes });

  const publish = onSubmit(async () => {
    const problem = problemWith(form);
    if (problem) throw new Error(problem);
    const project = await api.post<ProjectDetail>('/projects', form);
    await navigate(`/projects/${project.id}`, { replace: true });
  });

  return (
    <main className="wrap page narrow">
      <PageTitle>Start a project</PageTitle>
      <form className="stack loose" onSubmit={publish} noValidate>
        <h1>Start a project</h1>
        <section className="stack">
          <h2>What you’re building</h2>
          <Field
            label="Title"
            placeholder="Bus times for small towns"
            maxLength={90}
            value={form.title}
            onChange={(event) => change({ title: event.target.value })}
          />
          <TextArea
            label="What it does, and what “finished” means"
            hint="Say who it’s for and the first version you want to reach. Small and finished beats big and abandoned."
            rows={6}
            maxLength={1200}
            value={form.summary}
            onChange={(event) => change({ summary: event.target.value })}
          />
          <Select
            label="Topic"
            empty="Choose one"
            options={catalog.topics}
            value={form.topic}
            onChange={(event) => change({ topic: event.target.value })}
          />
          <Select
            label="Level"
            hint="The experience teammates need."
            options={catalog.levels}
            value={form.level}
            onChange={(event) => change({ level: event.target.value })}
          />
        </section>
        <section className="stack">
          <h2>Your role</h2>
          <RoleFields role={form.my_role} onChange={(role) => change({ my_role: role })} />
        </section>
        <section className="stack">
          <h2>Who you need</h2>
          {form.roles.map((role, index) => (
            <div key={index} className="box stack">
              <RoleFields
                role={role}
                onChange={(changed) =>
                  change({ roles: form.roles.map((other, i) => (i === index ? changed : other)) })
                }
              />
              {form.roles.length > 1 && (
                <div>
                  <button
                    type="button"
                    className="text-button danger"
                    onClick={() => change({ roles: form.roles.filter((_, i) => i !== index) })}
                  >
                    Remove this role
                  </button>
                </div>
              )}
            </div>
          ))}
          {form.roles.length < MAX_ROLES && (
            <div>
              <button
                type="button"
                className="button quiet"
                onClick={() => change({ roles: [...form.roles, NO_ROLE] })}
              >
                Add another role
              </button>
            </div>
          )}
        </section>
        <section className="stack">
          <h2>Time</h2>
          <Field
            label="How many weeks?"
            type="number"
            min={1}
            max={26}
            value={form.weeks || ''}
            onChange={(event) => change({ weeks: Number(event.target.value) })}
          />
          <Field
            label="Hours a week from each person"
            type="number"
            min={1}
            max={40}
            value={form.hours_per_week || ''}
            onChange={(event) => change({ hours_per_week: Number(event.target.value) })}
          />
          <Chips
            legend="Days you’ll usually work together"
            options={DAYS.map((label, value) => ({ value, label }))}
            chosen={form.days}
            onChange={(days) => change({ days })}
          />
          <Chips
            legend="Languages the team can use"
            options={asOptions(catalog.languages)}
            chosen={form.languages}
            onChange={(languages) => change({ languages })}
          />
        </section>
        <FormError>{error}</FormError>
        <div>
          <button className="button large" disabled={isBusy}>
            Publish project
          </button>
        </div>
      </form>
    </main>
  );
}

function RoleFields({ role, onChange }: { role: RoleInput; onChange: (role: RoleInput) => void }) {
  const { roles } = useCatalog();
  return (
    <>
      <Select
        label="Role"
        empty="Choose one"
        options={roles}
        value={role.name}
        onChange={(event) => onChange({ ...role, name: event.target.value })}
      />
      <SkillSelect
        label="Main skills, up to 3"
        chosen={role.skills}
        max={3}
        onAdd={(skill) => onChange({ ...role, skills: [...role.skills, skill] })}
      />
      {!!role.skills.length && (
        <Chips
          legend="Chosen skills (tap to remove)"
          options={asOptions(role.skills)}
          chosen={role.skills}
          onChange={(skills) => onChange({ ...role, skills })}
        />
      )}
    </>
  );
}

function problemWith(form: ProjectCreate): string {
  const isReady = (role: RoleInput) => role.name && role.skills.length;
  if (!form.title.trim()) return 'Give it a title.';
  if (!form.summary.trim()) return 'Describe the project.';
  if (!form.topic) return 'Choose a topic.';
  if (!isReady(form.my_role)) return 'Choose your own role and at least one skill for it.';
  if (!form.roles.every(isReady))
    return 'Every role you need has to have a name and at least one skill.';
  if (!form.days.length) return 'Pick at least one day.';
  return form.languages.length ? '' : 'Pick at least one language.';
}
