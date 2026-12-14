'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { toast } from 'sonner';

import { FieldGroup } from '@/components/ui/field';
import { useAppForm } from '@/lib/form';
import { getSafeNextPath } from '@/lib/safe-next';
import { login } from '../api/service';
import { loginSchema } from '../schemas/auth';

export function SignInForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = getSafeNextPath(searchParams.get('next'));

  const form = useAppForm({
    defaultValues: { email: '', password: '' },
    validators: { onSubmit: loginSchema },
    onSubmit: async ({ value }) => {
      try {
        await login(value);
        router.push(nextPath);
        router.refresh();
      } catch (error) {
        toast.error(error instanceof Error ? error.message : 'Unable to sign in');
      }
    }
  });

  return (
    <form
      className='flex flex-col gap-6'
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        event.stopPropagation();
        void form.handleSubmit();
      }}
    >
      <FieldGroup>
        <form.AppField
          name='email'
          children={(field) => (
            <field.TextField label='Email' type='email' autoComplete='email' required />
          )}
        />
        <form.AppField
          name='password'
          children={(field) => (
            <field.TextField
              label='Password'
              type='password'
              autoComplete='current-password'
              required
            />
          )}
        />
      </FieldGroup>
      <form.AppForm>
        <form.SubmitButton className='w-full'>Sign in</form.SubmitButton>
      </form.AppForm>
      <p className='text-muted-foreground text-center text-sm'>
        New here?{' '}
        <Link href='/auth/sign-up' className='text-foreground underline-offset-4 hover:underline'>
          Create an account
        </Link>
      </p>
    </form>
  );
}
