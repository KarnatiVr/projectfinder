import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router';
import { api } from '@/api/client';
import type { Me, Person } from '@/api/types';
import { useAuth, useMe } from '@/auth/AuthContext';
import { PageTitle } from '@/components/PageTitle';
import { FormError } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';
import { recordText } from '@/lib/format';
import { AboutPart, SkillsPart, TimePart } from './ProfileFields';
import { PROBLEMS, profileOf } from './profileForm';

export function ProfilePage() {
  const me = useMe();
  const { setMe } = useAuth();
  const [params] = useSearchParams();
  const [form, setForm] = useState(() => profileOf(me));
  const [isSaved, setIsSaved] = useState(false);
  const { onSubmit, isBusy, error } = useSubmit();
  const part = {
    form,
    change: (changes: Partial<typeof form>) => {
      setIsSaved(false);
      setForm({ ...form, ...changes });
    },
  };

  const save = onSubmit(async () => {
    const problem = PROBLEMS.skills(form) || PROBLEMS.about(form) || PROBLEMS.time(form);
    if (problem) throw new Error(problem);
    const saved = await api.put<Me>('/me', form);
    setMe(saved);
    setForm(profileOf(saved));
    setIsSaved(true);
  });

  return (
    <main className="wrap page narrow stack loose">
      <PageTitle>Your profile</PageTitle>
      <div className="stack">
        <h1>Your profile</h1>
        <p>
          {me.level}. {recordText(me.record)}.{' '}
          <Link to={`/people/${me.id}`}>See it as others do</Link>
        </p>
        <FormError>{params.get('problem') ?? ''}</FormError>
        {me.join_problem && <p className="notice">{me.join_problem}</p>}
      </div>
      <form className="stack loose" onSubmit={save} noValidate>
        <section className="stack">
          <h2>Skills</h2>
          <SkillsPart {...part} />
        </section>
        <section className="stack">
          <h2>Time and interests</h2>
          <TimePart {...part} />
        </section>
        <section className="stack">
          <h2>About you</h2>
          <AboutPart {...part} />
        </section>
        <FormError>{error}</FormError>
        <div className="row">
          <button className="button large" disabled={isBusy}>
            Save changes
          </button>
          <span role="status" className="good">
            {isSaved && 'Saved. Your matches use it from now on.'}
          </span>
        </div>
      </form>
      <Blocked />
      <Account />
    </main>
  );
}

function Account() {
  const { logOut } = useAuth();
  const me = useMe();
  const navigate = useNavigate();
  const { run, error } = useSubmit();
  // Home first: a page that needs an account would send them to the login page.
  async function leave() {
    await navigate('/');
    await logOut();
  }
  return (
    <section className="stack tight">
      <h2>Account</h2>
      <FormError>{error}</FormError>
      <p className="soft">Signed in as {me.email}</p>
      <div>
        <button className="text-button" onClick={() => void run(leave)}>
          Log out
        </button>
      </div>
    </section>
  );
}

function Blocked() {
  const { data: people, reload } = useLoad<Person[]>('/me/blocked');
  const { run, error } = useSubmit();
  if (!people?.length) return null;
  return (
    <section className="stack">
      <h2>People you blocked</h2>
      <FormError>{error}</FormError>
      <ul className="list">
        {people.map((person) => (
          <li key={person.id} className="row spread">
            {person.name}
            <button
              className="text-button"
              onClick={() => void run(() => api.delete(`/people/${person.id}/block`)).then(reload)}
            >
              Unblock
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
