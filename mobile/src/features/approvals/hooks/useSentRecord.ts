import type { QueryKey } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { useApprovalQuery } from './useApprovalQueries';

/** Another module's record that an employee sends for approval, such as leave (D-107). */
export interface SentRecord {
  id: string;
  version: number;
  /** The engine's, or the module's own, such as a draft. */
  status: string;
  /** None when nobody was asked: HR entered it, for one. */
  approval: { workflow_instance_id: string } | null;
}

/** The longest comment or reason that such a record keeps. */
export const RECORD_TEXT_MAX = 1000;

export interface Withdrawal {
  id: string;
  version: number;
  comment: string | null;
}

export interface SentRecordOptions {
  /** Undefined while it loads. */
  record: SentRecord | undefined;
  withdraw: (withdrawal: Withdrawal, headers: ActionHeaders) => Promise<unknown>;
  /** Everything the withdrawal changes, the approval included. */
  refresh: readonly QueryKey[];
  /** Opens the form of one that was returned; none where it is changed on the page itself. */
  onChange?: (id: string) => void;
  /** Whether the user may change the record, and so withdraw it as whoever sent it may: a
   * quotation is anybody's in reach of `sales.update` (D-126). By default only whoever sent it. */
  changer?: boolean;
}

/**
 * The approval of a record on its own page, and what whoever asked may still do: change one that
 * was returned, and withdraw it, or one in review whose workflow allows that. `SentRecordOutcome`
 * shows all of it.
 */
export function useSentRecord({
  record,
  withdraw,
  refresh,
  onChange,
  changer = false,
}: SentRecordOptions) {
  const { t } = useTranslation();
  const toast = useToast();
  const userId = useSessionSummary()?.userId;
  const [withdrawing, setWithdrawing] = useState(false);
  const approval = useApprovalQuery(
    record?.approval?.workflow_instance_id,
    record !== undefined,
  ).data;
  const withdrawal = useStepUpMutation(withdraw, refresh);
  const items: ActionItem[] = [];
  const asked = approval !== undefined && approval.requester?.id === userId;
  // The approval shows only to whoever is in it, but one that came back may always be withdrawn.
  if (record?.approval && (asked || changer)) {
    const returned = record.status === 'returned';
    if (returned && onChange) {
      items.push({
        key: 'edit',
        label: t('approvals.records.change'),
        icon: 'pencil-outline',
        onPress: () => onChange(record.id),
      });
    }
    if (returned || (record.status === 'in_review' && approval?.cancellable_in_review)) {
      items.push({
        key: 'withdraw',
        label: t('approvals.actions.withdraw'),
        icon: 'cancel',
        destructive: true,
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
      maxLength: RECORD_TEXT_MAX,
      onSubmit: async (comment: string | null) => {
        if (!record) return;
        await withdrawal.mutateAsync({ id: record.id, version: record.version, comment });
        setWithdrawing(false);
        toast(t('approvals.done.cancel'));
      },
    },
  };
}
