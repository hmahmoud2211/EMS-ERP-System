import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  AppText,
  DetailRow,
  QueryState,
  RelatedGroup,
  ScreenContainer,
  StatusBadge,
} from '@/components';
import { useLocalizedName } from '@/localization';

import { BinRow } from '../components/BinRow';
import { useWarehouseScreen } from '../hooks/useWarehouseScreen';

/** A warehouse: its branch, its address, and its bins. */
export function WarehouseScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { allowed, query, warehouse, title, actions, bins } = useWarehouseScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!warehouse) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <AppCard>
        <AppText variant="title" accessibilityRole="header">
          {title}
        </AppText>
        {warehouse.status === 'inactive' && (
          <StatusBadge label={t('records.status.inactive')} tone="neutral" />
        )}
        <DetailRow label={t('records.fields.code')} value={warehouse.code} ltr />
        <DetailRow
          label={t('inventory.warehouses.branch')}
          value={name(warehouse.branch.name_en, warehouse.branch.name_ar)}
        />
        <DetailRow label={t('inventory.warehouses.address')} value={warehouse.address} />
      </AppCard>
      <RelatedGroup
        title={t('inventory.bins.title')}
        query={bins.query}
        empty={t('inventory.bins.empty')}
        add={bins.add}
        renderItem={(bin) => <BinRow {...bins.row(bin)} />}
      />
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
