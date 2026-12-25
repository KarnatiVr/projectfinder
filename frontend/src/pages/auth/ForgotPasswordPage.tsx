import { useState } from 'react';
import { Link } from 'react-router';
import { api } from '@/api/client';
import { Field } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { useCatalog } from '@/auth/AuthContext';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { AuthLayout } from './AuthLayout';

export function ForgotPasswordPage() {
  const { has_email: hasEmail } = useCatalog();
  const [email, setEmail] = useState('');
  const [isSent, setIsSent] = useState(false);
  const { onSubmit, isBusy, error } = useSubmit();

  return (
    <AuthLayout title={isSent ? 'Check your email' : 'Reset your password'}>
      <PageTitle>Reset your password</PageTitle>
      {!hasEmail ? (
        <p>Password reset by email isn’t available yet.</p>
      ) : isSent ? (
        <p>
          If {email} has an account, a reset link is on its way. It works for 30 minutes. Look in
          spam if you don’t see it.
        </p>
      ) : (
        <>
          <p className="soft">We’ll email you a link to choose a new one.</p>
          <FormError>{error}</FormError>
          <form
            onSubmit={onSubmit(async () => {
              await api.post('/auth/forgot-password', { email });
              setIsSent(true);
            })}
          >
            <Field
              label="Email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
            <button className="button large" disabled={isBusy}>
              Send the link
            </button>
          </form>
        </>
      )}
      <p>
        <Link to="/login">Back to log in</Link>
      </p>
    </AuthLayout>
  );
}
