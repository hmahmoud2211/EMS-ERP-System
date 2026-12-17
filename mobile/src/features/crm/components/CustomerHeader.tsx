import { IdentityHeader, StatusBadge } from '@/components';
import { useTranslation } from 'react-i18next';

import type { CustomerRead } from '../api/crmApi';

export interface CustomerHeaderProps {
  customer: CustomerRead;
  /** Its name in the interface language. */
  name: string;
}

/** The top of a customer's page: its name, its number, and whether it is out of use. */
export function CustomerHeader({ customer, name }: CustomerHeaderProps) {
  const { t } = useTranslation();
  return (
    <IdentityHeader name={name} detail={customer.number}>
      <StatusBadge label={t(`crm.customers.kinds.${customer.kind}`)} tone="info" />
      {customer.status === 'inactive' && (
        <StatusBadge label={t('records.status.inactive')} tone="neutral" />
      )}
    </IdentityHeader>
  );
}
