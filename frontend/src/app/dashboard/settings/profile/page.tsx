import { ProfileSettings } from '@/features/settings/components/profile-settings';
import { requireUser } from '@/lib/session';

export const metadata = {
  title: 'Dashboard: Profile settings'
};

export default async function Page() {
  await requireUser();
  return <ProfileSettings />;
}
