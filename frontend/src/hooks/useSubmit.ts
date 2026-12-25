import { useState, type SubmitEvent } from 'react';

/** Runs an action once at a time and keeps the sentence to show when it fails. */
export function useSubmit() {
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState('');

  async function run(action: () => Promise<unknown>): Promise<boolean> {
    if (isBusy) return false;
    setIsBusy(true);
    setError('');
    try {
      await action();
      return true;
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'Something went wrong. Try again.');
      return false;
    } finally {
      setIsBusy(false);
    }
  }

  const onSubmit = (action: () => Promise<unknown>) => (event: SubmitEvent) => {
    event.preventDefault();
    void run(action);
  };

  return { run, onSubmit, isBusy, error, setError };
}
