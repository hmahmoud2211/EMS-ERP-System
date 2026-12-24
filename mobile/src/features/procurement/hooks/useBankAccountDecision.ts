import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useSessionSummary } from '@/hooks/useSessionSummary';

import { type SupplierBankAccountRead, supplierBankAccountsApi } from '../api/suppliersApi';
import { bankAccounts } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';

interface Decided {
  id: string;
  version: number;
}
const REFRESH = [bankAccounts.keys.all];

/** What may be done about a supplier's bank account: whoever asked takes the request back, and
 * somebody else approves or rejects it (SoD-09). The API checks both again. */
export function useBankAccountDecision(account: SupplierBankAccountRead | undefined) {
  const { t } = useTranslation();
  const userId = useSessionSummary()?.userId;
  const { run } = useRecordAction(
    ({ id, version, action }: Decided & { action: 'cancel' | 'close' }, headers) =>
      supplierBankAccountsApi.act(id, action, { version }, headers),
    REFRESH,
  );
  const approve = useReasonSheet<Decided>({
    send: ({ id, version }, note, headers) =>
      supplierBankAccountsApi.act(id, 'approve', { version, note }, headers),
    refresh: REFRESH,
    title: t('procurement.bank.approveTitle'),
    message: t('procurement.bank.approveMessage'),
    label: t('procurement.bank.approveNote'),
    confirmLabel: t('procurement.bank.approve'),
    done: t('procurement.bank.approveDone'),
  });
  const reject = useReasonSheet<Decided>({
    send: ({ id, version }, note, headers) =>
      supplierBankAccountsApi.act(id, 'reject', { version, note }, headers),
    refresh: REFRESH,
    title: t('procurement.bank.rejectTitle'),
    message: t('procurement.bank.rejectMessage'),
    label: t('procurement.bank.reason'),
    confirmLabel: t('procurement.bank.reject'),
    done: t('procurement.bank.rejectDone'),
    destructive: true,
    required: true,
  });
  const pending = account?.status === 'pending';
  const own = account?.requested_by?.id === userId;
  const end = (action: 'cancel' | 'close') => {
    if (!account) return;
    void run({
      send: { id: account.id, version: account.version, action },
      confirm: {
        title: t(`procurement.bank.${action}Title`),
        message: t(`procurement.bank.${action}Message`),
        confirmLabel: t(`procurement.bank.${action}`),
        destructive: true,
      },
      done: t(`procurement.bank.${action}Done`),
    });
  };
  const items: ActionItem[] = [];
  if (account && pending && !own) {
    const { id, version } = account;
    items.push(
      {
        key: 'approve',
        label: t('procurement.bank.approve'),
        icon: 'check-circle-outline',
        onPress: () => approve.open({ id, version }),
      },
      {
        key: 'reject',
        label: t('procurement.bank.reject'),
        icon: 'close-circle-outline',
        destructive: true,
        onPress: () => reject.open({ id, version }),
      },
    );
  }
  if ((pending && own) || account?.status === 'approved') {
    const action = pending ? 'cancel' : 'close';
    items.push({
      key: action,
      label: t(`procurement.bank.${action}`),
      icon: 'cancel',
      destructive: true,
      onPress: () => end(action),
    });
  }
  return {
    items,
    /** Whoever asked can't decide, and whoever decides is told what to check. */
    notice: pending ? (own ? ('waits' as const) : ('check' as const)) : null,
    approve: approve.sheet,
    reject: reject.sheet,
  };
}
