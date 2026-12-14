import { redirect } from 'next/navigation';

import { requireUser } from '@/lib/session';

export default async function Page() {
  await requireUser();
  redirect('/dashboard/settings/profile');
}
