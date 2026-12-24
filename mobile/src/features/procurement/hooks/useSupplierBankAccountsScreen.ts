import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useMomentText } from '@/hooks/useMomentText';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { isolateLtr, joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { SupplierBankAccountRead } from '../api/suppliersApi';
import { bankAccounts, MANAGE_BANK_DETAILS } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useSupplierFilter } from './useSupplierFilter';

const STATUSES = ['pending', 'approved', 'rejected', 'cancelled', 'closed'] as const;

/** The accounts suppliers are paid to (SoD-09): first those that wait for somebody, or, from a
 * supplier's page, all of its own. */
export function useSupplierBankAccountsScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const moment = useMomentText();
  const { supplierId } = useLocalSearchParams<{ supplierId?: string }>();
  const allowed = usePermissions().can(MANAGE_BANK_DETAILS);
  const status = useStatusFilter(STATUSES, supplierId ? null : 'pending');
  const supplier = useSupplierFilter(allowed, supplierId);
  const of = supplier.picker.value;
  return {
    allowed,
    statuses: status.filter,
    supplier: supplier.picker,
    filtered: status.filtered || supplier.filtered,
    clear: () => {
      status.clear();
      supplier.clear();
    },
    query: bankAccounts.useList('', allowed, { ...status.filters, ...supplier.filters }),
    row: (account: SupplierBankAccountRead) => ({
      title: text.named(account.supplier),
      subtitle: joinDetails([
        account.bank_name,
        account.number_ending
          ? t('bank.ending', { ending: isolateLtr(account.number_ending) })
          : t('bank.hidden'),
      ]),
      meta: joinDetails([moment(account.created_at), account.requested_by?.display_name]),
      status: account.status,
      onPress: () =>
        router.push({
          pathname: ROUTES.supplierBankAccount,
          params: { bankAccountId: account.id },
        }),
    }),
    // Whose it is has to be known.
    create: of
      ? {
          label: t('procurement.bank.new'),
          onPress: () =>
            router.push({ pathname: ROUTES.newSupplierBankAccount, params: { supplierId: of } }),
        }
      : null,
  };
}
