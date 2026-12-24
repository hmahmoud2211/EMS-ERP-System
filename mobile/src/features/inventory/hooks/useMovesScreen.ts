import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useListSort } from '@/hooks/useListSort';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { MoveListItem } from '../api/stockApi';
import { products, VIEW } from './useCatalogueQueries';
import { useMoveKinds } from './useMoveKinds';
import { useMoveRow } from './useMoveRow';
import { moves } from './useStockQueries';
import { useWarehouseFilter } from './useWarehouseFilter';

/** The ledger: everything that moved, or what moved of one product. It is never changed. */
export function useMovesScreen() {
  const name = useLocalizedName();
  const { productId } = useLocalSearchParams<{ productId?: string }>();
  const allowed = usePermissions().can(VIEW);
  const product = products.useOne(productId, allowed).data;
  const kinds = useMoveKinds();
  const place = useWarehouseFilter(allowed);
  const { row } = useMoveRow();
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'oldest', label: 'sort.oldest', sort: 'created_at' },
  ]);
  return {
    allowed,
    /** Whose movements these are, if not everything's. */
    of: product ? name(product.name_en, product.name_ar) : null,
    kinds: kinds.filter,
    warehouse: place.warehouse,
    sort,
    filtered: kinds.filtered || place.filtered,
    clear: () => {
      kinds.clear();
      place.clear();
    },
    query: moves.useList('', allowed, {
      ...(productId ? { product_id: productId } : {}),
      ...kinds.filters,
      ...place.filters,
      ...filters,
    }),
    row: (move: MoveListItem) => ({
      ...row(move),
      onPress: () =>
        router.push({
          pathname: ROUTES.stockOperation,
          params: { operationId: move.operation_id },
        }),
    }),
  };
}
