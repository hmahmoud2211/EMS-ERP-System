import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useReveal } from '@/hooks/useReveal';
import { usePermissions } from '@/permissions';

import { supplierBankAccountsApi } from '../api/suppliersApi';
import { useBankAccountDecision } from './useBankAccountDecision';
import { bankAccounts, MANAGE_BANK_DETAILS, VIEW } from './useProcurementQueries';

/** One account of a supplier: whose, who asked, who decided, and what may be done about it. */
export function useSupplierBankAccountScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { bankAccountId = '' } = useLocalSearchParams<{ bankAccountId: string }>();
  const allowed = can(MANAGE_BANK_DETAILS);
  const query = bankAccounts.useOne(bankAccountId, allowed);
  const account = query.data;
  const decision = useBankAccountDecision(account);
  const reveal = useReveal<string>(supplierBankAccountsApi.number, () => t('bank.number'));
  const items: ActionItem[] = [];
  if (account) {
    const { id, status } = account;
    const supplierId = account.supplier.id;
    items.push({
      key: 'number',
      label: t('procurement.bank.show'),
      icon: 'eye-outline',
      onPress: () => reveal.show(id),
    });
    if (status === 'approved') {
      items.push({
        key: 'replace',
        label: t('procurement.bank.replace'),
        icon: 'swap-horizontal',
        onPress: () =>
          router.push({
            pathname: ROUTES.newSupplierBankAccount,
            params: { supplierId, replacesId: id },
          }),
      });
    }
    if (can(VIEW)) {
      items.push({
        key: 'supplier',
        label: t('procurement.bank.openSupplier'),
        icon: 'truck-outline',
        onPress: () => router.push({ pathname: ROUTES.supplier, params: { supplierId } }),
      });
    }
  }
  return { allowed, query, account, decision, items, reveal: reveal.sheet };
}
