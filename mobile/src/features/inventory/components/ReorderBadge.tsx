import { useTranslation } from 'react-i18next';

import { StatusBadge } from '@/components';

export interface ReorderBadgeProps {
  due: boolean;
  belowMinimum: boolean;
}

/** That a product has run low in a warehouse, or lower than it ever should; nothing otherwise. */
export function ReorderBadge({ due, belowMinimum }: ReorderBadgeProps) {
  const { t } = useTranslation();
  if (belowMinimum)
    return <StatusBadge label={t('inventory.reorder.belowMinimum')} tone="danger" />;
  return due ? <StatusBadge label={t('inventory.reorder.due')} tone="warning" /> : null;
}
