import { AuthShell } from '@/features/auth/components/auth-shell';
import { SignUpForm } from '@/features/auth/components/sign-up-form';

export const metadata = {
  title: 'Create account'
};

export default function SignUpPage() {
  return (
    <AuthShell
      title='Create account'
      description='Register to create workspaces, upload documents, and ask cited questions.'
    >
      <SignUpForm />
    </AuthShell>
  );
}
