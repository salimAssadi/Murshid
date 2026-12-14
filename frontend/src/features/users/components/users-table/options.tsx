import { WORKSPACE_ROLES } from '../../api/types';

export const ROLE_OPTIONS = WORKSPACE_ROLES.map((role) => ({
  value: role,
  label: role.charAt(0).toUpperCase() + role.slice(1)
}));
