import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, AppTab } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStatusActions } from '@/hooks/useStatusActions';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { suppliersApi } from '../api/suppliersApi';
import { suppliers, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useSupplierDecision } from './useSupplierDecision';

type SupplierTab = 'details' | 'contacts' | 'prices' | 'performance';

/** One supplier (D-166), with the parts of it that the API says the user may see. */
export function useSupplierScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { can } = usePermissions();
  const { supplierId = '' } = useLocalSearchParams<{ supplierId: string }>();
  const [tab, setTab] = useState<SupplierTab>('details');
  const allowed = can(VIEW);
  const query = suppliers.useOne(supplierId, allowed);
  const supplier = query.data;
  const title = supplier ? text.named(supplier) : t('procurement.suppliers.one');
  const decision = useSupplierDecision(supplier);
  const status = useStatusActions({
    api: suppliersApi,
    refresh: suppliers.keys.all,
    record: supplier,
    name: title,
    allowed: supplier?.can_manage ?? false,
    deletable: true,
    onDeleted: () => goBack(ROUTES.suppliers),
  });
  const params = { supplierId };
  const open: ActionItem[] = [];
  if (supplier?.can_manage) {
    open.push({
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editSupplier, params }),
    });
  }
  if (supplier?.can_manage_bank_accounts) {
    open.push({
      key: 'bank-accounts',
      label: t('procurement.suppliers.bankAccounts'),
      icon: 'bank-outline',
      onPress: () => router.push({ pathname: ROUTES.supplierBankAccounts, params }),
    });
  }
  const tabs: SupplierTab[] = supplier?.can_view_prices
    ? ['details', 'contacts', 'prices', 'performance']
    : ['details', 'contacts', 'performance'];
  return {
    allowed,
    query,
    supplier,
    title,
    tabs: {
      tabs: tabs.map((value): AppTab<SupplierTab> => ({
        value,
        label: t(`procurement.suppliers.tabs.${value}`),
      })),
      value: tab,
      onChange: setTab,
    },
    actions: [...open, ...decision.items, ...status],
    sheets: decision.sheets,
  };
}
