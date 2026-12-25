import type { ProfileUpdate } from '@/api/types';
import { useCatalog, useMe } from '@/auth/AuthContext';
import { asOptions, Chips } from '@/components/Chips';
import { Field, Select, TextArea } from '@/components/Fields';
import { SkillSelect } from '@/components/SkillSelect';
import { DAYS } from '@/lib/format';

export interface PartProps {
  form: ProfileUpdate;
  change: (changes: Partial<ProfileUpdate>) => void;
}

const MAX_SKILLS = 15;

export function SkillsPart({ form, change }: PartProps) {
  const { has_github: hasGitHub } = useCatalog();
  const { github_login: gitHub } = useMe();
  return (
    <div className="stack">
      {hasGitHub && (
        <div className="box row spread">
          <div className="stack tight">
            <strong>{gitHub ? `GitHub connected as ${gitHub}` : 'Connect GitHub'}</strong>
            <span className="soft small">
              {gitHub
                ? 'Your repositories were added below as proof.'
                : 'Finds your skills in your public repositories and links them as proof.'}
            </span>
          </div>
          <a className="button quiet" href="/api/auth/github">
            {gitHub ? 'Check again' : 'Connect'}
          </a>
        </div>
      )}
      <SkillSelect
        label="Your skills"
        hint="Skills with proof count twice as much in matching."
        chosen={form.skills.map((skill) => skill.name)}
        max={MAX_SKILLS}
        onAdd={(name) => change({ skills: [...form.skills, { name, proof_url: '' }] })}
      />
      {form.skills.map((skill) => (
        <div key={skill.name} className="row" style={{ alignItems: 'end', flexWrap: 'nowrap' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <Field
              label={skill.name}
              placeholder="Link to something you made, if you have one"
              inputMode="url"
              maxLength={300}
              value={skill.proof_url}
              onChange={(event) =>
                change({
                  skills: form.skills.map((other) =>
                    other === skill ? { ...skill, proof_url: event.target.value } : other,
                  ),
                })
              }
            />
          </div>
          <button
            type="button"
            className="text-button"
            aria-label={`Remove ${skill.name}`}
            onClick={() => change({ skills: form.skills.filter((other) => other !== skill) })}
          >
            Remove
          </button>
        </div>
      ))}
    </div>
  );
}

export function AboutPart({ form, change }: PartProps) {
  const { statuses } = useCatalog();
  return (
    <div className="stack" style={{ gap: 20 }}>
      <Field
        label="Your name"
        autoComplete="name"
        maxLength={80}
        value={form.name}
        onChange={(event) => change({ name: event.target.value })}
      />
      <Field
        label="Mobile number"
        hint="10 digits. Never shown to other people."
        type="tel"
        inputMode="numeric"
        autoComplete="tel-national"
        maxLength={10}
        value={form.mobile}
        onChange={(event) => change({ mobile: event.target.value })}
      />
      <Select
        label="What do you do right now?"
        empty="Choose one"
        options={statuses}
        value={form.status}
        onChange={(event) => change({ status: event.target.value })}
      />
      <Field
        label="City (optional)"
        maxLength={80}
        value={form.city}
        onChange={(event) => change({ city: event.target.value })}
      />
      <TextArea
        label="About you (optional)"
        hint="What you want to learn or build next."
        maxLength={600}
        value={form.about}
        onChange={(event) => change({ about: event.target.value })}
      />
    </div>
  );
}

export function TimePart({ form, change }: PartProps) {
  const { languages, topics } = useCatalog();
  return (
    <div className="stack loose">
      <Field
        label="Hours you can give each week"
        hint="Be honest. A small number you keep is better than a big one you don’t."
        type="number"
        min={1}
        max={40}
        required
        value={form.hours_per_week || ''}
        onChange={(event) => change({ hours_per_week: Number(event.target.value) })}
      />
      <Chips
        legend="Days you’re usually free"
        options={DAYS.map((label, value) => ({ value, label }))}
        chosen={form.days}
        onChange={(days) => change({ days })}
      />
      <Chips
        legend="Languages you can work in"
        options={asOptions(languages)}
        chosen={form.languages}
        onChange={(chosen) => change({ languages: chosen })}
      />
      <Chips
        legend="Topics that interest you"
        options={asOptions(topics)}
        chosen={form.interests}
        onChange={(interests) => change({ interests })}
      />
    </div>
  );
}
