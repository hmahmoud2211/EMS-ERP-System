import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import {
  adjustmentsApi,
  countsApi,
  dueRulesApi,
  reorderRulesApi,
  reservationsApi,
} from '../api/stockControlApi';
import {
  binsApi,
  fetchProductStock,
  movesApi,
  operationsApi,
  serialsApi,
  stockApi,
  warehousesApi,
} from '../api/stockApi';
import { products } from './useCatalogueQueries';

/** The grants of the stock (PERMISSIONS §4.4). */
export const MANAGE_WAREHOUSES = 'inventory.warehouses.manage';
export const MOVE = 'inventory.moves.create';
export const SEE_COSTS = 'inventory.valuation.view';
export const RESERVE = 'inventory.reservations.manage';
export const COUNT = 'inventory.counts.manage';
export const APPROVE = 'inventory.adjustments.approve';

export const warehouses = resourceQueries('inventory-warehouses', warehousesApi);
export const bins = resourceQueries('inventory-bins', binsApi);
export const stock = resourceQueries('inventory-stock', stockApi, { counted: true });
export const operations = resourceQueries('inventory-operations', operationsApi);
export const moves = resourceQueries('inventory-moves', movesApi);
export const serials = resourceQueries('inventory-serials', serialsApi);
export const reservations = resourceQueries('inventory-reservations', reservationsApi);
export const adjustments = resourceQueries('inventory-adjustments', adjustmentsApi);
export const counts = resourceQueries('inventory-counts', countsApi);
export const reorderRules = resourceQueries('inventory-reorder-rules', reorderRulesApi);
export const dueRules = resourceQueries('inventory-due-rules', dueRulesApi);

/** What is free to use shows beside when to order again. */
export const AFTER_RULE_CHANGE = [reorderRules.keys.all, dueRules.keys.all];

/** What changes as soon as something moves, or is kept for somebody. A product's own page has its
 * stock under the product's keys. */
export const AFTER_STOCK_CHANGE = [
  stock.keys.all,
  operations.keys.all,
  moves.keys.all,
  serials.keys.all,
  reservations.keys.all,
  products.keys.all,
  ...AFTER_RULE_CHANGE,
];
/** What an adjustment touches: a count shows what became of its own. */
export const AFTER_ADJUSTMENT = [...AFTER_STOCK_CHANGE, adjustments.keys.all, counts.keys.all];

/** How much there is of a product, in the warehouses that the user sees. */
export function useProductStockQuery(productId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...products.keys.detail(productId), 'stock'],
    queryFn: ({ signal }) => fetchProductStock(productId, signal),
    enabled,
  });
}
