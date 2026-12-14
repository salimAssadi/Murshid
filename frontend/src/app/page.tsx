import { redirect } from 'next/navigation';

import { getAccessToken } from '@/lib/auth-token';

export default async function Page() {
  const token = await getAccessToken();
  redirect(token ? '/dashboard/overview' : '/auth/sign-in');
}
