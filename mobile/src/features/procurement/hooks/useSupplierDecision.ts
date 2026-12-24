import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';

import { type SupplierRead, suppliersApi } from '../api/suppliersApi';
import { AFTER_SUPPLIER_CHANGE } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';

interface Decided {
  id: string;
  version: number;
}

/** Putting a supplier on the approved list, or refusing it, for whoever may
 * (`procurement.suppliers.approve`). */
export function useSupplierDecision(supplier: SupplierRead | undefined) {
  const { t } = useTranslation();
  const approve = useReasonSheet<Decided>({
    send: ({ id, version }, note, headers) =>
      suppliersApi.act(id, 'approve', { version, note }, headers),
    refresh: AFTER_SUPPLIER_CHANGE,
    title: t('procurement.suppliers.approveTitle'),
    message: t('procurement.suppliers.approveMessage'),
    label: t('procurement.suppliers.approveNote'),
    confirmLabel: t('procurement.suppliers.approveConfirm'),
    done: t('procurement.suppliers.approveDone'),
  });
  const refuse = useReasonSheet<Decided>({
    send: ({ id, version }, note, headers) =>
      suppliersApi.act(id, 'refuse', { version, note }, headers),
    refresh: AFTER_SUPPLIER_CHANGE,
    title: t('procurement.suppliers.refuseTitle'),
    message: t('procurement.suppliers.refuseMessage'),
    label: t('procurement.suppliers.refuseNote'),
    confirmLabel: t('procurement.suppliers.refuseConfirm'),
    done: t('procurement.suppliers.refuseDone'),
    destructive: true,
    required: true,
  });
  const items: ActionItem[] = [];
  if (supplier?.can_approve) {
    const { id, version, approval_status: status } = supplier;
    // One out of use isn't put on the list.
    if (status !== 'approved' && supplier.status === 'active') {
      items.push({
        key: 'approve',
        label: t('procurement.suppliers.approve'),
        icon: 'check-decagram-outline',
        onPress: () => approve.open({ id, version }),
      });
    }
    if (status !== 'refused') {
      items.push({
        key: 'refuse',
        label: t('procurement.suppliers.refuse'),
        icon: 'close-circle-outline',
        destructive: true,
        onPress: () => refuse.open({ id, version }),
      });
    }
  }
  return { items, sheets: [approve.sheet, refuse.sheet] as const };
}
