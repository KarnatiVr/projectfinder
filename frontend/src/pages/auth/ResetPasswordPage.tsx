import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { api } from '@/api/client';
import type { Me } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Field } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { AuthLayout } from './AuthLayout';

export function ResetPasswordPage() {
  // After the #, so the token never reaches server logs.
  const token = useLocation().hash.slice(1);
  const navigate = useNavigate();
  const { setMe } = useAuth();
  const [password, setPassword] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();

  return (
    <AuthLayout title="Choose a new password">
      <PageTitle>Choose a new password</PageTitle>
      <FormError>
        {token ? error : 'This link is incomplete. Open it again from the email.'}
      </FormError>
      <form
        onSubmit={onSubmit(async () => {
          setMe(await api.post<Me>('/auth/reset-password', { token, password }));
          await navigate('/feed', { replace: true });
        })}
      >
        <Field
          label="New password"
          hint="At least 8 characters."
          type="password"
          autoComplete="new-password"
          minLength={8}
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <button className="button large" disabled={isBusy || !token}>
          Save and log in
        </button>
      </form>
      <p>
        <Link to="/forgot-password">Send a new link</Link>
      </p>
    </AuthLayout>
  );
}
