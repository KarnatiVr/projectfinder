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

export function SignupPage() {
  const { me, setMe } = useAuth();
  const [params] = useSearchParams();
  const [form, setForm] = useState({ name: '', email: '', mobile: '', password: '' });
  const { onSubmit, isBusy, error } = useSubmit();
  const input = (key: keyof typeof form) => ({
    value: form[key],
    required: true,
    onChange: (event: { target: { value: string } }) =>
      setForm({ ...form, [key]: event.target.value }),
  });

  const next = safeNext(params.get('next'));
  if (me)
    return (
      <Navigate to={me.is_onboarded ? next : `/welcome?next=${encodeURIComponent(next)}`} replace />
    );
  return (
    <AuthLayout title="Create your account">
      <PageTitle>Sign up</PageTitle>
      <p className="soft">Free. Next you’ll set up the profile we match you with.</p>
      <FormError>{error}</FormError>
      <GitHubButton label="Sign up with GitHub" />
      <form onSubmit={onSubmit(async () => setMe(await api.post<Me>('/auth/signup', form)))}>
        <Field label="Your name" autoComplete="name" maxLength={80} {...input('name')} />
        <Field label="Email" type="email" autoComplete="email" {...input('email')} />
        <Field
          label="Mobile number"
          hint="10 digits. Never shown to other people."
          type="tel"
          inputMode="numeric"
          autoComplete="tel-national"
          pattern="[6-9][0-9]{9}"
          title="10 digits, without +91"
          maxLength={10}
          {...input('mobile')}
        />
        <Field
          label="Password"
          hint="At least 8 characters."
          type="password"
          autoComplete="new-password"
          minLength={8}
          {...input('password')}
        />
        <button className="button large" disabled={isBusy}>
          Create account
        </button>
      </form>
      <p className="soft small">
        By creating an account you agree to the <Link to="/terms">terms</Link> and{' '}
        <Link to="/privacy">privacy page</Link>.
      </p>
      <p>
        Have an account? <Link to={`/login?${params}`}>Log in</Link>
      </p>
    </AuthLayout>
  );
}
