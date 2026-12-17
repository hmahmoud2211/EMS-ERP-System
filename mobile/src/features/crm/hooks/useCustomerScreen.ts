import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, AppTab } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStatusActions } from '@/hooks/useStatusActions';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { customersApi } from '../api/crmApi';
import { customers, VIEW } from './useCrmQueries';
import { useCrmText } from './useCrmText';

const TABS = ['details', 'contacts', 'business', 'activities'] as const;
type CustomerTab = (typeof TABS)[number];

/** One customer (D-121). Whether the user may see it, and change it, is the API's to say. */
export function useCustomerScreen() {
  const { t } = useTranslation();
  const text = useCrmText();
  const { can } = usePermissions();
  const { customerId = '' } = useLocalSearchParams<{ customerId: string }>();
  const [tab, setTab] = useState<CustomerTab>('details');
  const allowed = can(VIEW);
  const query = customers.useOne(customerId, allowed);
  const customer = query.data;
  const name = text.named(customer) ?? t('crm.customers.one');
  const params = { customerId };
  const status = useStatusActions({
    api: customersApi,
    refresh: customers.keys.all,
    record: customer,
    name,
    allowed: customer?.can_update ?? false,
    deletable: customer?.can_delete ?? false,
    onDeleted: () => goBack(ROUTES.customers),
  });
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () => router.push({ pathname: ROUTES.editCustomer, params }),
  };
  return {
    allowed,
    query,
    customer,
    title: name,
    tabs: {
      tabs: TABS.map((value): AppTab<CustomerTab> => ({
        value,
        label: t(`crm.customers.tabs.${value}`),
      })),
      value: tab,
      onChange: setTab,
    },
    actions: customer?.can_update ? [edit, ...status] : [],
  };
}
