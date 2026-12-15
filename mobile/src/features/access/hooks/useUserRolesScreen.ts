import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { useUserQuery } from '@/features/users';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { AssignmentRead } from '../api/accessApi';
import type { AssignRoleValues } from '../schemas/assignRoleSchema';
import { roleName } from '../utils/roles';
import { useAssignRoleMutation, useRevokeAssignmentMutation } from './useAccessMutations';
import { useAssignmentsQuery } from './useAccessQueries';

/** The roles an account holds here (`access.assignments.view`), given and removed (`…manage`). */
export function useUserRolesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const format = useFormatters();
  const toast = useToast();
  const confirm = useConfirm();
  const { can } = usePermissions();
  const { userId = '' } = useLocalSearchParams<{ userId: string }>();
  const allowed = can('access.assignments.view');
  const manage = can('access.assignments.manage');
  const user = useUserQuery(userId, allowed && can('users.view'));
  const query = useAssignmentsQuery(userId, allowed);
  const assign = useAssignRoleMutation(userId);
  const revoke = useRevokeAssignmentMutation(userId);
  const [assigning, setAssigning] = useState(false);
  const remove = async (assignment: AssignmentRead) => {
    const role = roleName(assignment.role, name);
    const confirmed = await confirm({
      title: t('access.assignments.removeTitle', { role }),
      message: t('access.assignments.removeMessage'),
      confirmLabel: t('access.assignments.remove'),
      destructive: true,
    });
    if (!confirmed) return;
    await revoke.mutateAsync(assignment.id).then(
      () => toast(t('access.assignments.removed')),
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  };
  const dates = (assignment: AssignmentRead) => {
    const { valid_from: from, valid_until: until } = assignment;
    if (until) return t('access.assignments.until', { date: format.date(until) });
    if (from && new Date(from) > new Date()) {
      return t('access.assignments.since', { date: format.date(from) });
    }
    return null;
  };
  return {
    allowed,
    person: user.data?.display_name ?? null,
    query,
    row: (assignment: AssignmentRead) => ({
      role: roleName(assignment.role, name),
      scopeType: assignment.scope_type,
      scopeId: assignment.scope_id,
      dates: dates(assignment),
      onRemove: manage ? () => void remove(assignment) : undefined,
    }),
    assign: manage
      ? {
          open: () => setAssigning(true),
          visible: assigning,
          close: () => setAssigning(false),
          submit: async ({ role_id, scope_type, scope_id }: AssignRoleValues) => {
            const scope = scope_type === 'organization' ? null : scope_id;
            await assign.mutateAsync({ role_id: role_id ?? '', scope_type, scope_id: scope });
            setAssigning(false);
            toast(t('access.assignments.assigned'));
          },
        }
      : null,
  };
}
