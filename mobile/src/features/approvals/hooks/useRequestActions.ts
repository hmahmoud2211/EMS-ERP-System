import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type ActionItem, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { type ApprovalRead, type RequestRead, requestsApi } from '../api/approvalsApi';
import { isEditable } from '../utils/approvalStatuses';
import { AFTER_APPROVAL_ACTION } from './useApprovalQueries';

type Change =
  | { name: 'submit'; id: string; version: number }
  | { name: 'cancel'; id: string; version: number; comment: string | null }
  | { name: 'delete'; id: string };

/**
 * What the requester may do now: change and submit a draft or a returned request, delete a draft,
 * and withdraw one that was returned, or one in review whose workflow allows it.
 */
export function useRequestActions(
  request: RequestRead | undefined,
  approval: ApprovalRead | undefined,
) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const [withdrawing, setWithdrawing] = useState(false);
  const change = useStepUpMutation(async ({ name, id, ...body }: Change, headers) => {
    if (name === 'delete') await requestsApi.remove(id);
    else await requestsApi.act(id, name, body, headers);
  }, AFTER_APPROVAL_ACTION);
  const items: ActionItem[] = [];
  if (request) {
    const { id, version, status } = request;
    const run = async (action: Change, after?: () => void) => {
      try {
        await change.mutateAsync(action);
        toast(t(`approvals.done.${action.name}`));
        after?.();
      } catch (error) {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      }
    };
    const submit = async () => {
      const confirmed = await confirm({
        title: t('approvals.confirm.submitTitle'),
        message: t('approvals.confirm.submitMessage'),
        confirmLabel: t('approvals.actions.submit'),
      });
      if (confirmed) await run({ name: 'submit', id, version });
    };
    const remove = async () => {
      const confirmed = await confirm({
        title: t('approvals.confirm.deleteTitle'),
        message: t('approvals.confirm.deleteMessage'),
        confirmLabel: t('actions.delete'),
        destructive: true,
      });
      if (confirmed) {
        await run({ name: 'delete', id }, () => router.canGoBack() && router.back());
      }
    };
    if (isEditable(status)) {
      items.push(
        {
          key: 'edit',
          label: t('actions.edit'),
          icon: 'pencil-outline',
          onPress: () => router.push({ pathname: ROUTES.editRequest, params: { requestId: id } }),
        },
        {
          key: 'submit',
          label: t('approvals.actions.submit'),
          icon: 'send-outline',
          onPress: () => void submit(),
        },
      );
    }
    if (status === 'returned' || (status === 'in_review' && approval?.cancellable_in_review)) {
      items.push({
        key: 'cancel',
        label: t('approvals.actions.withdraw'),
        icon: 'cancel',
        destructive: true,
        onPress: () => setWithdrawing(true),
      });
    }
    if (status === 'draft') {
      items.push({
        key: 'delete',
        label: t('actions.delete'),
        icon: 'delete-outline',
        destructive: true,
        onPress: () => void remove(),
      });
    }
  }
  return {
    items,
    withdraw: {
      visible: withdrawing,
      onClose: () => setWithdrawing(false),
      onSubmit: async (comment: string | null) => {
        if (!request) return;
        const { id, version } = request;
        await change.mutateAsync({ name: 'cancel', id, version, comment });
        setWithdrawing(false);
        toast(t('approvals.done.cancel'));
      },
    },
  };
}
