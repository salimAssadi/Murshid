import { NotificationSettings } from '@/features/settings/components/notification-settings';
import { requireUser } from '@/lib/session';

export const metadata = {
  title: 'Dashboard: Notification settings'
};

export default async function Page() {
  await requireUser();
  return <NotificationSettings />;
}
