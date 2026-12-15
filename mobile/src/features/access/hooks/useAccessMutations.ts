import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { accessApi, type AssignmentCreate, rolesApi } from '../api/accessApi';
import { accessKeys, roles } from './useAccessQueries';

type RoleCreate = Parameters<typeof rolesApi.create>[0];
type RoleUpdate = Parameters<typeof rolesApi.update>[1];

// A role the administrator holds may change their own permissions too.
const AFTER_ROLE = [roles.keys.all, bootstrapKeys.all];

export function useCreateRoleMutation() {
  return useStepUpMutation((body: RoleCreate) => rolesApi.create(body), AFTER_ROLE);
}

export function useUpdateRoleMutation(id: string) {
  return useStepUpMutation((body: RoleUpdate) => rolesApi.update(id, body), AFTER_ROLE);
}

export function useDeleteRoleMutation(id: string) {
  return useStepUpMutation(() => rolesApi.remove(id), [roles.keys.lists(), bootstrapKeys.all]);
}

export function useAssignRoleMutation(userId: string) {
  return useStepUpMutation(
    (body: Omit<AssignmentCreate, 'user_id'>) => accessApi.assign({ ...body, user_id: userId }),
    [accessKeys.assignments(userId), bootstrapKeys.all],
  );
}

export function useRevokeAssignmentMutation(userId: string) {
  return useStepUpMutation(
    (assignmentId: string) => accessApi.revoke(assignmentId),
    [accessKeys.assignments(userId), bootstrapKeys.all],
  );
}
