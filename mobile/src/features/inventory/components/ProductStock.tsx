import { useTranslation } from 'react-i18next';

import { ActionList, AppCard, DetailRow, ListGroup, ListItem, QueryState } from '@/components';

import type { ProductRead } from '../api/catalogueApi';
import { useProductStock } from '../hooks/useProductStock';

/** What is in stock of a product: on hand, kept for somebody, damaged, and free to use. */
export function ProductStock({ product }: { product: ProductRead }) {
  const { t } = useTranslation();
  const { query, rows, cost, warehouses, links } = useProductStock(product);
  return (
    <>
      {rows ? (
        <AppCard title={t('inventory.products.counting')}>
          {rows.map(({ key, ...row }) => (
            <DetailRow key={key} {...row} />
          ))}
          {cost && <DetailRow label={t('inventory.stock.fields.averageCost')} value={cost} />}
        </AppCard>
      ) : (
        <QueryState query={query} />
      )}
      <ListGroup title={t('inventory.stock.byWarehouse')}>
        {warehouses.map((each) => (
          <ListItem
            key={each.id}
            title={each.title}
            subtitle={each.detail}
            value={each.value}
            icon="warehouse"
          />
        ))}
      </ListGroup>
      <ActionList title={t('inventory.stock.history')} items={links} />
    </>
  );
}
