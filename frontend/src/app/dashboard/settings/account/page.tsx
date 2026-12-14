import { AccountSettings } from '@/features/settings/components/account-settings';
import { requireUser } from '@/lib/session';

export const metadata = {
  title: 'Dashboard: Account settings'
};

export default async function Page() {
  await requireUser();
  return <AccountSettings />;
}
