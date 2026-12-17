import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { usePermissions } from '@/permissions';

import { type LeaveRequestRead, leaveRequestsApi } from '../api/leaveApi';
import { MAX_REASON } from '../schemas/leaveSchemas';
import { AFTER_LEAVE_CHANGE, useOwnBalancesQuery } from './useLeaveQueries';

interface Cancellation {
  id: string;
  version: number;
  reason: string | null;
}

/**
 * What else may be done with a leave (D-107), beside its approval. One's own approved leave is
 * cancelled until it begins; somebody else's by HR, who say why. A certificate can come later, as
 * long as the leave is to be decided or approved.
 */
export function useLeaveActions(request: LeaveRequestRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const { can, moduleOn } = usePermissions();
  const [cancelling, setCancelling] = useState(false);
  const me = useOwnBalancesQuery(moduleOn('leave')).data?.employee.id;
  const cancel = useStepUpMutation(
    ({ id, ...body }: Cancellation, headers) => leaveRequestsApi.act(id, 'cancel', body, headers),
    AFTER_LEAVE_CHANGE,
  );
  const own = request !== undefined && request.employee.id === me;
  const manages = can('leave.requests.manage');
  const items: ActionItem[] = [];
  if (request && (own || manages)) {
    const { id, status } = request;
    if (status === 'in_review' || status === 'approved') {
      items.push({
        key: 'documents',
        label: t('leave.documents.add'),
        icon: 'paperclip',
        onPress: () =>
          router.push({ pathname: ROUTES.leaveDocuments, params: { leaveRequestId: id } }),
      });
    }
    if (status === 'approved' && (!own || request.starts_on > today)) {
      items.push({
        key: 'cancel',
        label: t('leave.cancel.action'),
        icon: 'calendar-remove-outline',
        destructive: true,
        onPress: () => setCancelling(true),
      });
    }
  }
  return {
    items,
    cancel: {
      visible: cancelling,
      onClose: () => setCancelling(false),
      title: t('leave.cancel.title'),
      message: t(own ? 'leave.cancel.ownMessage' : 'leave.cancel.message'),
      label: t('leave.fields.reason'),
      required: !own,
      maxLength: MAX_REASON,
      confirmLabel: t('leave.cancel.action'),
      destructive: true,
      onSubmit: async (reason: string | null) => {
        if (!request) return;
        await cancel.mutateAsync({ id: request.id, version: request.version, reason });
        setCancelling(false);
        toast(t('leave.cancel.done'));
      },
    },
  };
}
