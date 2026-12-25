import { useState } from 'react';
import { api } from '@/api/client';
import type { CheckQuestion } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { PageTitle } from '@/components/PageTitle';
import { FormError, Loading, Problem } from '@/components/Status';
import { useLoad } from '@/hooks/useLoad';
import { useSubmit } from '@/hooks/useSubmit';

interface Result {
  passed: boolean;
  hints: Record<string, string>;
}

/** A few situations every project lead meets. Wrong answers explain themselves, then try again. */
export function AccountabilityCheck() {
  const { refresh } = useAuth();
  const {
    data: questions,
    error: problem,
    reload,
  } = useLoad<CheckQuestion[]>('/me/accountability-check');
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [hints, setHints] = useState<Record<string, string>>({});
  const { onSubmit, isBusy, error } = useSubmit();

  if (problem && !questions) return <Problem message={problem.message} retry={reload} />;
  if (!questions) return <Loading />;
  return (
    <main className="wrap page narrow">
      <PageTitle>Before you lead a team</PageTitle>
      <form
        className="stack loose"
        onSubmit={onSubmit(async () => {
          if (Object.keys(answers).length < questions.length)
            throw new Error('Answer every question.');
          const result = await api.post<Result>('/me/accountability-check', { answers });
          setHints(result.hints);
          if (result.passed) await refresh();
          else throw new Error('Almost. Read the notes and change those answers.');
        })}
      >
        <div className="stack">
          <h1>Before you lead a team</h1>
          <p>
            People will give your project their evenings. These {questions.length} questions are
            about what you owe them. You answer them once.
          </p>
        </div>
        {questions.map((question) => (
          <fieldset key={question.id} className="stack" style={{ gap: 10 }}>
            <legend style={{ padding: 0, marginBottom: 6, fontWeight: 700 }}>
              {question.text}
            </legend>
            {question.options.map((option, index) => (
              <label key={option} className="option">
                <input
                  type="radio"
                  name={question.id}
                  checked={answers[question.id] === index}
                  onChange={() => setAnswers({ ...answers, [question.id]: index })}
                />
                {option}
              </label>
            ))}
            {hints[question.id] && <p className="notice bad">{hints[question.id]}</p>}
          </fieldset>
        ))}
        <FormError>{error}</FormError>
        <div>
          <button className="button large" disabled={isBusy}>
            Continue
          </button>
        </div>
      </form>
    </main>
  );
}
