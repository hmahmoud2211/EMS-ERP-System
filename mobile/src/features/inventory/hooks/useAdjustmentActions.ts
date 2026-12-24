import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { type ConfirmOptions } from '@/hooks/useConfirm';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { useToast } from '@/components';

import { type AdjustmentRead, adjustmentsApi } from '../api/stockControlApi';
import { MAX_NOTE } from '../constants/stock';
import { AFTER_ADJUSTMENT, APPROVE } from './useStockQueries';

interface Decision {
  id: string;
  version: number;
  action: 'approve' | 'cancel';
}

/** What may be done about an adjustment that waits: whoever asked withdraws it, and somebody else
 * decides (SoD-08). The API checks both again. */
export function useAdjustmentActions(adjustment: AdjustmentRead | undefined) {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const userId = useSessionSummary()?.userId;
  const [rejecting, setRejecting] = useState(false);
  const decide = useRecordAction(
    ({ id, version, action }: Decision, headers) =>
      adjustmentsApi.act(id, action, { version }, headers),
    AFTER_ADJUSTMENT,
  );
  const reject = useStepUpMutation(
    ({ id, ...body }: { id: string; version: number; note: string | null }, headers) =>
      adjustmentsApi.act(id, 'reject', body, headers),
    AFTER_ADJUSTMENT,
  );
  const pending = adjustment?.status === 'pending' ? adjustment : null;
  const own = pending?.requested_by?.id === userId;
  const run = (action: Decision['action'], question: Omit<ConfirmOptions, 'confirmLabel'>) => {
    if (!pending) return;
    void decide.run({
      send: { id: pending.id, version: pending.version, action },
      confirm: { ...question, confirmLabel: t(`inventory.adjustments.actions.${action}`) },
      done: t(`inventory.adjustments.done.${action}`),
    });
  };
  const items: ActionItem[] = [];
  if (pending && !own && can(APPROVE)) {
    items.push(
      {
        key: 'approve',
        label: t('inventory.adjustments.actions.approve'),
        icon: 'check-circle-outline',
        onPress: () =>
          run('approve', {
            title: t('inventory.adjustments.approveTitle'),
            message: t('inventory.adjustments.approveMessage'),
          }),
      },
      {
        key: 'reject',
        label: t('inventory.adjustments.actions.reject'),
        icon: 'close-circle-outline',
        destructive: true,
        onPress: () => setRejecting(true),
      },
    );
  }
  if (pending && own) {
    items.push({
      key: 'cancel',
      label: t('inventory.adjustments.actions.cancel'),
      icon: 'cancel',
      destructive: true,
      onPress: () =>
        run('cancel', {
          title: t('inventory.adjustments.cancelTitle'),
          message: t('inventory.adjustments.cancelMessage'),
          destructive: true,
        }),
    });
  }
  return {
    items,
    /** Whoever asked can't decide, and is told who does. */
    waits: pending !== null && own,
    reject: {
      visible: rejecting,
      onClose: () => setRejecting(false),
      title: t('inventory.adjustments.rejectTitle'),
      message: t('inventory.adjustments.rejectMessage'),
      label: t('inventory.adjustments.rejectReason'),
      confirmLabel: t('inventory.adjustments.actions.reject'),
      maxLength: MAX_NOTE,
      destructive: true,
      required: true,
      onSubmit: async (note: string | null) => {
        if (!pending) return;
        await reject.mutateAsync({ id: pending.id, version: pending.version, note });
        setRejecting(false);
        toast(t('inventory.adjustments.done.reject'));
      },
    },
  };
}
