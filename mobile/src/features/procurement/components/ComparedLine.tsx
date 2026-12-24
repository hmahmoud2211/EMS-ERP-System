import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem } from '@/components';
import { joinDetails } from '@/localization';

import type { ComparedLineRow } from '../hooks/useCompareQuotationsScreen';

/** Everybody's price for one thing that was asked for, the lowest marked. */
export function ComparedLine({ title, detail, prices }: ComparedLineRow) {
  const { t } = useTranslation();
  const lowest = t('procurement.compare.lineLowest');
  return (
    <ListGroup title={joinDetails([title, detail])}>
      {prices.map(({ id, name, value, detail: each, lowest: isLowest }) => (
        <ListItem
          key={id}
          title={name}
          subtitle={each}
          meta={isLowest ? lowest : undefined}
          value={value}
          icon={isLowest ? 'check-circle-outline' : null}
        />
      ))}
    </ListGroup>
  );
}
