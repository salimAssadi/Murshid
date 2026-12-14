import PageContainer from '@/components/layout/page-container';
import { SettingsNav } from '@/features/settings/components/settings-nav';
import { requireUser } from '@/lib/session';

export default async function SettingsLayout({ children }: { children: React.ReactNode }) {
  await requireUser();
  return (
    <PageContainer
      pageTitle='Settings'
      pageDescription='Manage your profile, account, models, and preferences.'
    >
      <div className='flex flex-col gap-6 lg:flex-row lg:gap-10'>
        <aside className='shrink-0 lg:w-48'>
          <SettingsNav />
        </aside>
        <div className='min-w-0 flex-1 lg:max-w-2xl'>{children}</div>
      </div>
    </PageContainer>
  );
}
