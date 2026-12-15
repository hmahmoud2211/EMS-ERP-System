import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { usePermissions } from '@/permissions';

import { type DelegationRead, delegationsApi } from '../api/approvalsApi';
import { delegationStatus } from '../utils/delegationValues';
import { approvalTasks, delegations } from './useApprovalQueries';

/** Who decides for whom while away: the user's own, given and received; everyone's for whoever
 * manages them (`approvals.delegations.manage`). */
export function useDelegationsScreen() {
  const { t } = useTranslation();
  const userId = useSessionSummary()?.userId;
  const { can } = usePermissions();
  const manages = can('approvals.delegations.manage');
  const allowed = can('approvals.tasks.act') || manages;
  const revoke = useRecordAction(
    (id: string, headers) => delegationsApi.act(id, 'revoke', {}, headers),
    [delegations.keys.all, approvalTasks.keys.all],
  );
  const end = (delegation: DelegationRead) =>
    revoke.run({
      send: delegation.id,
      confirm: {
        title: t('approvals.delegations.endTitle'),
        message: t('approvals.delegations.endMessage', {
          name: delegation.delegate?.display_name ?? '',
        }),
        confirmLabel: t('approvals.delegations.end'),
        destructive: true,
      },
      done: t('approvals.delegations.ended'),
    });
  return {
    allowed,
    query: delegations.useList('', allowed),
    /** Ending one's own, or anyone's with the grant, while it hasn't ended. */
    endOf: (delegation: DelegationRead) =>
      delegationStatus(delegation, new Date()) !== 'ended' &&
      (manages || delegation.delegator?.id === userId)
        ? () => void end(delegation)
        : undefined,
    create: can('employees.directory.view')
      ? {
          label: t('approvals.delegations.new'),
          onPress: () => router.push(ROUTES.newDelegation),
        }
      : null,
  };
}
