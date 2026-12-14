'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';

import { FieldGroup } from '@/components/ui/field';
import { useAppForm } from '@/lib/form';
import { register } from '../api/service';
import { registerSchema } from '../schemas/auth';

export function SignUpForm() {
  const router = useRouter();

  const form = useAppForm({
    defaultValues: { full_name: '', email: '', password: '' },
    validators: { onSubmit: registerSchema },
    onSubmit: async ({ value }) => {
      try {
        await register(value);
        router.push('/dashboard/workspaces');
        router.refresh();
      } catch (error) {
        toast.error(error instanceof Error ? error.message : 'Unable to create the account');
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
          name='full_name'
          children={(field) => (
            <field.TextField label='Full name' autoComplete='name' required />
          )}
        />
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
              autoComplete='new-password'
              required
            />
          )}
        />
      </FieldGroup>
      <form.AppForm>
        <form.SubmitButton className='w-full'>Create account</form.SubmitButton>
      </form.AppForm>
      <p className='text-muted-foreground text-center text-sm'>
        Already have an account?{' '}
        <Link href='/auth/sign-in' className='text-foreground underline-offset-4 hover:underline'>
          Sign in
        </Link>
      </p>
    </form>
  );
}
