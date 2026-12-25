import { useState, type SubmitEvent } from 'react';
import { Navigate, useNavigate, useSearchParams } from 'react-router';
import { api } from '@/api/client';
import type { Experience, Me } from '@/api/types';
import { useAuth, useMe } from '@/auth/AuthContext';
import { PageTitle } from '@/components/PageTitle';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { NEXT_KEY, safeNext } from '@/lib/format';
import { AboutPart, SkillsPart, TimePart } from './ProfileFields';
import { PROBLEMS, profileOf } from './profileForm';

const QUESTIONS: [keyof Experience, string][] = [
  ['has_finished_alone', 'I’ve finished a project of my own'],
  ['has_worked_in_team', 'I’ve built something in a team'],
  ['has_put_live', 'Something I built is live and people used it'],
  ['has_been_paid', 'I’ve been paid to do this work'],
];
const STEPS = ['Your skills', 'Your experience', 'About you', 'Your time and interests'];

/** A new person's profile, one part at a time. Everything is saved at the end. */
export function WelcomePage() {
  const me = useMe();
  const { setMe } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [step, setStep] = useState(0);
  const [form, setForm] = useState(() => profileOf(me));
  const [experience, setExperience] = useState<Experience>({
    has_finished_alone: false,
    has_worked_in_team: false,
    has_put_live: false,
    has_been_paid: false,
  });
  const { run, isBusy, error, setError } = useSubmit();
  const part = {
    form,
    change: (changes: Partial<typeof form>) => setForm({ ...form, ...changes }),
  };

  const next = safeNext(params.get('next') ?? sessionStorage.getItem(NEXT_KEY));

  if (me.is_onboarded && !isBusy) return <Navigate to={next} replace />;

  function go(to: number) {
    setError('');
    setStep(to);
    window.scrollTo(0, 0);
  }

  function goOn(event: SubmitEvent) {
    event.preventDefault();
    const problem = [PROBLEMS.skills, () => '', PROBLEMS.about, PROBLEMS.time][step]?.(form);
    if (problem) setError(problem);
    else if (step < STEPS.length - 1) go(step + 1);
    else
      void run(async () => {
        setMe(await api.put<Me>('/me', { ...form, experience }));
        await navigate(next, { replace: true });
      });
  }

  return (
    <main className="wrap page narrow">
      <PageTitle>Set up your profile</PageTitle>
      <form className="stack loose" onSubmit={goOn} noValidate>
        <div className="stack">
          <p className="soft">
            Step {step + 1} of {STEPS.length}
          </p>
          <h1>{STEPS[step]}</h1>
        </div>
        {step === 0 && (
          <>
            <FormError>{params.get('problem') ?? ''}</FormError>
            <SkillsPart {...part} />
          </>
        )}
        {step === 1 && (
          <fieldset className="stack">
            <legend style={{ padding: 0, marginBottom: 12 }}>
              Tick what’s true for you. It sets your starting level, and finished projects here
              raise it.
            </legend>
            {QUESTIONS.map(([key, text]) => (
              <label key={key} className="option">
                <input
                  type="checkbox"
                  checked={experience[key]}
                  onChange={(event) =>
                    setExperience({ ...experience, [key]: event.target.checked })
                  }
                />
                {text}
              </label>
            ))}
            <p className="soft">None of these yet? That’s who beginner projects are for.</p>
          </fieldset>
        )}
        {step === 2 && <AboutPart {...part} />}
        {step === 3 && <TimePart {...part} />}
        <FormError>{error}</FormError>
        <div className="row">
          <button className="button large" disabled={isBusy}>
            {step < STEPS.length - 1 ? 'Continue' : 'Finish'}
          </button>
          {step > 0 && (
            <button type="button" className="button quiet large" onClick={() => go(step - 1)}>
              Back
            </button>
          )}
        </div>
      </form>
    </main>
  );
}
