import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';

import type { SupplierRowText } from '../hooks/useSuppliersScreen';
import { SupplierBadge } from './SupplierBadge';

/** A supplier in a list: its name, number, and categories, then where it is. */
export function SupplierRow({ approval, inactive, ...row }: SupplierRowText) {
  const { t } = useTranslation();
  const status = inactive
    ? t('records.status.inactive')
    : t(`procurement.suppliers.approval.${approval}`);
  return (
    <ListItem
      {...row}
      trailing={<SupplierBadge approval={approval} inactive={inactive} />}
      accessibilityLabel={[row.title, row.subtitle, row.meta, status]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
    />
  );
}
