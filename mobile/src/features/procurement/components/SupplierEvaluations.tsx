import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, IconButton, ListItem, RelatedGroup } from '@/components';

import type { SupplierRead } from '../api/suppliersApi';
import { SCORE_PARTS } from '../constants/procurement';
import { useProcurementText } from '../hooks/useProcurementText';
import { useSupplierEvaluations } from '../hooks/useSupplierEvaluations';

/** How a supplier does: its averages over every evaluation, then each of them. */
export function SupplierEvaluations({ supplier }: { supplier: SupplierRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { query, row, add } = useSupplierEvaluations(supplier);
  const { performance } = supplier;
  return (
    <>
      {performance && (
        <AppCard title={t('procurement.evaluations.average')}>
          {(['overall', ...SCORE_PARTS] as const).map((part) => (
            <DetailRow
              key={part}
              label={t(`procurement.evaluations.${part}`)}
              value={text.score(performance[part])}
            />
          ))}
        </AppCard>
      )}
      <RelatedGroup
        title={t('procurement.evaluations.title')}
        query={query}
        empty={t('procurement.evaluations.none')}
        add={add}
        renderItem={(evaluation) => {
          const { remove, ...texts } = row(evaluation);
          return (
            <ListItem
              {...texts}
              trailing={remove && <IconButton icon="delete-outline" {...remove} />}
            />
          );
        }}
      />
    </>
  );
}
