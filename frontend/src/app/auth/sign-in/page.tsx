import { Suspense } from 'react';

import { AuthShell } from '@/features/auth/components/auth-shell';
import { SignInForm } from '@/features/auth/components/sign-in-form';

export const metadata = {
  title: 'Sign in'
};

export default function SignInPage() {
  return (
    <AuthShell title='Sign in' description='Use your Murshid account to open the knowledge workspace.'>
      <Suspense>
        <SignInForm />
      </Suspense>
    </AuthShell>
  );
}
