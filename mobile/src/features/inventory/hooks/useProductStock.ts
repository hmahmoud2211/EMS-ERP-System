import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { isZeroDecimal } from '@/utils/decimals';

import type { ProductRead } from '../api/catalogueApi';
import { useProductStockQuery } from './useStockQueries';
import { useStockText } from './useStockText';

/** How much there is of a product, in all and in each warehouse, and where its history opens. */
export function useProductStock(product: ProductRead) {
  const { t } = useTranslation();
  const text = useStockText();
  const query = useProductStockQuery(product.id, product.kind !== 'service');
  const held = query.data;
  const params = { productId: product.id };
  const links: ActionItem[] = [
    {
      key: 'moves',
      label: t('inventory.moves.title'),
      icon: 'swap-horizontal',
      onPress: () => router.push({ pathname: ROUTES.stockMoves, params }),
    },
  ];
  if (product.tracking === 'serial') {
    links.push({
      key: 'serials',
      label: t('inventory.serials.title'),
      icon: 'numeric',
      onPress: () => router.push({ pathname: ROUTES.serialNumbers, params }),
    });
  }
  const amounts = [
    ['quantity', held?.quantity],
    ['reserved', held?.reserved_quantity],
    ['damaged', held?.damaged_quantity],
    ['available', held?.available_quantity],
  ] as const;
  return {
    query,
    rows: held
      ? amounts.map(([key, amount]) => ({
          key,
          label: t(`inventory.stock.fields.${key}`),
          value: text.quantity(amount ?? '0', held.unit),
        }))
      : null,
    /** Only for whoever may see what stock cost. */
    cost: held?.average_cost ? text.money(held.average_cost) : null,
    warehouses: (held?.warehouses ?? []).map((each) => ({
      id: each.warehouse.id,
      title: text.named(each.warehouse),
      value: text.quantity(each.quantity, product.unit),
      detail: isZeroDecimal(each.reserved_quantity)
        ? undefined
        : t('inventory.stock.reservedOf', {
            quantity: text.quantity(each.reserved_quantity, product.unit),
          }),
    })),
    links,
  };
}
