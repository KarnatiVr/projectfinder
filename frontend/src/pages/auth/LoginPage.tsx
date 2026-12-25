import { useState } from 'react';
import { Link, Navigate, useSearchParams } from 'react-router';
import { api } from '@/api/client';
import type { Me } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';
import { Field } from '@/components/Fields';
import { PageTitle } from '@/components/PageTitle';
import { FormError } from '@/components/Status';
import { useSubmit } from '@/hooks/useSubmit';
import { safeNext } from '@/lib/format';
import { AuthLayout } from './AuthLayout';
import { GitHubButton } from './GitHubButton';

export function LoginPage() {
  const { me, setMe } = useAuth();
  const [params] = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const { onSubmit, isBusy, error } = useSubmit();

  if (me) return <Navigate to={safeNext(params.get('next'))} replace />;
  return (
    <AuthLayout title="Log in">
      <PageTitle>Log in</PageTitle>
      <FormError>{error || (params.get('problem') ?? '')}</FormError>
      <GitHubButton label="Continue with GitHub" />
      <form
        onSubmit={onSubmit(async () =>
          setMe(await api.post<Me>('/auth/login', { email, password })),
        )}
      >
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        <button className="button large" disabled={isBusy}>
          Log in
        </button>
      </form>
      <div className="row spread">
        <Link to={`/signup?${params}`}>Create an account</Link>
        <Link to="/forgot-password">Forgot your password?</Link>
      </div>
    </AuthLayout>
  );
}
