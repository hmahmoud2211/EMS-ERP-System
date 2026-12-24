import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';
import { isZeroDecimal } from '@/utils/decimals';

import type { StockOnHand } from '../api/stockApi';
import { KIND_ICONS } from '../constants/products';
import { VIEW } from './useCatalogueQueries';
import { stock } from './useStockQueries';
import { useStockText } from './useStockText';
import { useWarehouseFilter } from './useWarehouseFilter';

/** What is in stock: a row for each product in a bin, and for each of its lots or items. */
export function useStockScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const { warehouseId } = useLocalSearchParams<{ warehouseId?: string }>();
  const allowed = usePermissions().can(VIEW);
  const search = useListSearch();
  const place = useWarehouseFilter(allowed, warehouseId);
  const { sort, filters } = useListSort([
    { key: 'number', label: 'inventory.stock.byProduct' },
    { key: 'bin', label: 'inventory.stock.byBin', sort: 'location_code' },
  ]);
  return {
    allowed,
    search,
    place,
    sort,
    filtered: search.filtered || place.filtered,
    clear: () => {
      search.clear();
      place.clear();
    },
    query: stock.useList(search.term, allowed, { ...place.filters, ...filters }),
    row: ({ product, location, lot, serial, ...held }: StockOnHand) => ({
      title: text.named(product),
      subtitle: joinDetails([product.number, text.label(lot?.number, serial?.number)]),
      meta: joinDetails([
        text.place(location),
        location.holds_damaged && t('inventory.bins.damaged'),
        !isZeroDecimal(held.reserved_quantity) &&
          t('inventory.stock.reservedOf', {
            quantity: text.quantity(held.reserved_quantity, product.unit),
          }),
      ]),
      value: text.quantity(held.quantity, product.unit),
      icon: KIND_ICONS[product.kind],
      onPress: () => router.push({ pathname: ROUTES.product, params: { productId: product.id } }),
    }),
  };
}
