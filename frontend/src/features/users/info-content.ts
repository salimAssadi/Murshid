import type { InfobarContent } from '@/components/ui/infobar';

export const usersInfoContent: InfobarContent = {
  title: 'Workspace members',
  sections: [
    {
      title: 'Who appears here',
      description:
        'This table lists people who belong to the active workspace. Names, emails, and roles come from Murshid, not from demo data.'
    },
    {
      title: 'Roles',
      description:
        'Admin can add members, change roles, and remove members. Manager and Member can open the workspace. The workspace owner stays an admin and cannot be removed.'
    },
    {
      title: 'Adding a member',
      description:
        'The person must already have a Murshid account. Enter their email and choose Admin, Manager, or Member.'
    }
  ]
};
