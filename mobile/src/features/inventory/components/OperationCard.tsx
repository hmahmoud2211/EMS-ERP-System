import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';

import type { OperationRead } from '../api/stockApi';
import { useStockText } from '../hooks/useStockText';

export interface OperationCardProps {
  operation: OperationRead;
  when: string | undefined;
}

/** What an operation did, where, when, and who recorded it. */
export function OperationCard({ operation, when }: OperationCardProps) {
  const { t } = useTranslation();
  const text = useStockText();
  const { warehouse, to_warehouse: to } = operation;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {t(`inventory.moves.kinds.${operation.kind}`)}
      </AppText>
      <DetailRow label={t('inventory.operations.number')} value={operation.number} ltr />
      <DetailRow
        label={t(to ? 'inventory.operations.from' : 'inventory.warehouses.one')}
        value={text.named(warehouse)}
      />
      {to && <DetailRow label={t('inventory.operations.to')} value={text.named(to)} />}
      <DetailRow label={t('inventory.operations.when')} value={when} />
      <DetailRow label={t('inventory.operations.by')} value={operation.created_by?.display_name} />
      {operation.note && (
        <DetailRow label={t('inventory.operations.note')} value={operation.note} />
      )}
    </AppCard>
  );
}
