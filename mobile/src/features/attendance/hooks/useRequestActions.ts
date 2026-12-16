import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import { useApprovalQuery } from '@/features/approvals';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import {
  type CorrectionRead,
  correctionsApi,
  overtimeApi,
  type OvertimeRead,
} from '../api/requestsApi';
import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';
import { AFTER_REQUEST_CHANGE } from './useAttendanceQueries';

const APIS = { corrections: correctionsApi, overtime: overtimeApi };

/**
 * The approval of a correction or of overtime, and what whoever asked may still do: change one
 * that was returned, and withdraw it, or one in review whose workflow allows that.
 */
export function useRequestActions(
  kind: RequestKind,
  request: CorrectionRead | OvertimeRead | undefined,
) {
  const { t } = useTranslation();
  const toast = useToast();
  const userId = useSessionSummary()?.userId;
  const [withdrawing, setWithdrawing] = useState(false);
  const approval = useApprovalQuery(
    request?.approval?.workflow_instance_id,
    request !== undefined,
  ).data;
  const cancel = useStepUpMutation(
    (
      { id, ...body }: { id: string; version: number; comment: string | null },
      headers,
    ): Promise<unknown> => APIS[kind].act(id, 'cancel', body, headers),
    AFTER_REQUEST_CHANGE,
  );
  const items: ActionItem[] = [];
  const routes = REQUEST_KINDS[kind];
  if (request && approval && approval.requester?.id === userId) {
    const returned = request.status === 'returned';
    if (returned) {
      items.push({
        key: 'edit',
        label: t('attendance.requests.change'),
        icon: 'pencil-outline',
        onPress: () =>
          router.push({ pathname: routes.edit, params: { [routes.param]: request.id } }),
      });
    }
    if (returned || (request.status === 'in_review' && approval.cancellable_in_review)) {
      items.push({
        key: 'cancel',
        label: t('approvals.actions.withdraw'),
        icon: 'cancel',
        onPress: () => setWithdrawing(true),
      });
    }
  }
  return {
    approval,
    items,
    withdraw: {
      visible: withdrawing,
      onClose: () => setWithdrawing(false),
      onSubmit: async (comment: string | null) => {
        if (!request) return;
        await cancel.mutateAsync({ id: request.id, version: request.version, comment });
        setWithdrawing(false);
        toast(t('approvals.done.cancel'));
      },
    },
  };
}
