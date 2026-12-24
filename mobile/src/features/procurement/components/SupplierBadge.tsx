import { useTranslation } from 'react-i18next';

import { StatusBadge } from '@/components';

import type { SupplierApproval } from '../api/suppliersApi';
import { APPROVAL_LOOKS } from '../constants/procurement';

export interface SupplierBadgeProps {
  approval: SupplierApproval;
  inactive?: boolean;
}

/** Whether a supplier is on the approved list, or out of use, which goes before that. */
export function SupplierBadge({ approval, inactive = false }: SupplierBadgeProps) {
  const { t } = useTranslation();
  return inactive ? (
    <StatusBadge label={t('records.status.inactive')} tone="neutral" />
  ) : (
    <StatusBadge
      label={t(`procurement.suppliers.approval.${approval}`)}
      {...APPROVAL_LOOKS[approval]}
    />
  );
}
