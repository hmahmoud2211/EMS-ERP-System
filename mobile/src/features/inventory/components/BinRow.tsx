import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';

import type { BinRowText } from '../hooks/useWarehouseScreen';

/** A bin of a warehouse: its code, its name, and whether it holds what is damaged. */
export function BinRow({ title, subtitle, damaged, inactive, open }: BinRowText) {
  const { t } = useTranslation();
  const badge = inactive
    ? ({ label: t('records.status.inactive'), tone: 'neutral' } as const)
    : damaged && ({ label: t('inventory.bins.damaged'), tone: 'warning' } as const);
  return (
    <ListItem
      title={title}
      subtitle={subtitle}
      icon="map-marker-outline"
      trailing={badge && <StatusBadge {...badge} />}
      accessibilityLabel={[title, subtitle, badge && badge.label]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={open}
    />
  );
}
