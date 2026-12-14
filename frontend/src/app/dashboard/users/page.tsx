import PageContainer from '@/components/layout/page-container';
import UserListingPage from '@/features/users/components/user-listing';
import { searchParamsCache } from '@/lib/searchparams';
import type { SearchParams } from 'nuqs/server';
import { usersInfoContent } from '@/features/users/info-content';
import { UserFormSheetTrigger } from '@/features/users/components/user-form-sheet';
import { listMembers } from '@/features/workspaces/api/data';
import { requireWorkspace } from '@/lib/session';

export const metadata = {
  title: 'Users'
};

type PageProps = {
  searchParams: Promise<SearchParams>;
};

export default async function UsersPage(props: PageProps) {
  const session = await requireWorkspace();
  const workspace = session.workspace!;
  const searchParams = await props.searchParams;
  searchParamsCache.parse(searchParams);

  const members = await listMembers(workspace.id);
  const canManage = members.some(
    (member) => member.user_id === session.user.id && member.role === 'admin'
  );

  return (
    <PageContainer
      pageTitle='Users'
      pageDescription={`Members of ${workspace.name} and their workspace roles.`}
      infoContent={usersInfoContent}
      pageHeaderAction={canManage ? <UserFormSheetTrigger /> : null}
    >
      <UserListingPage
        workspaceId={workspace.id}
        canManage={canManage}
        ownerId={workspace.owner_id}
      />
    </PageContainer>
  );
}
