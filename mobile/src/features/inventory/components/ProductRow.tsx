import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';

import type { ProductRowText } from '../hooks/useProductsScreen';

/** A product in a list: its name, its number and category, then its brand and model. */
export function ProductRow({ inactive, open, ...row }: ProductRowText) {
  const { t } = useTranslation();
  const status = t('records.status.inactive');
  return (
    <ListItem
      {...row}
      onPress={open}
      trailing={inactive && <StatusBadge label={status} tone="neutral" />}
      accessibilityLabel={[row.title, row.subtitle, row.meta, inactive && status]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
    />
  );
}
