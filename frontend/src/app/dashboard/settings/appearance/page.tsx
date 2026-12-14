import { AppearanceSettings } from '@/features/settings/components/appearance-settings';
import { requireUser } from '@/lib/session';

export const metadata = {
  title: 'Dashboard: Appearance settings'
};

export default async function Page() {
  await requireUser();
  return <AppearanceSettings />;
}
