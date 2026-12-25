import {
  type PageRequest,
  type ListFilters,
  listRequest,
  apiClient,
  resourceApi,
  type ListResponse,
  type Schema,
} from '@/api';

export type ReservationRead = Schema<'StockReservationRead'>;
export type AdjustmentListItem = Schema<'StockAdjustmentListItem'>;
export type AdjustmentLine = Omit<Schema<'StockAdjustmentLineRead'>, 'unit_cost'> &
  Partial<Pick<Schema<'StockAdjustmentLineRead'>, 'unit_cost'>>;
export type AdjustmentRead = Schema<'StockAdjustmentRead'>;
export type AdjustmentReason = Schema<'AdjustmentReason'>;
export type AdjustmentCreate = Schema<'StockAdjustmentCreate'>;
export type CountListItem = Schema<'InventoryCountListItem'>;
export type CountRead = Schema<'InventoryCountRead'>;
export type CountLine = Schema<'CountLineRead'>;
export type CountedLine = Schema<'CountedLine'>;
export type ReorderRuleRead = Schema<'ReorderRuleRead'>;

export const reservationsApi = resourceApi<
  ReservationRead,
  ReservationRead,
  Schema<'StockReservationCreate'>,
  never
>('/stock-reservations');

export const adjustmentsApi = resourceApi<
  AdjustmentListItem,
  AdjustmentRead,
  AdjustmentCreate,
  never
>('/stock-adjustments');

export const countsApi = {
  ...resourceApi<CountListItem, CountRead, Schema<'InventoryCountCreate'>, never>(
    '/inventory-counts',
  ),
  async lines(
    countId: string,
    request: PageRequest,
    filters: ListFilters,
  ): Promise<ListResponse<CountLine>> {
    const config = listRequest('', request, filters);
    const { data } = await apiClient.get<ListResponse<CountLine>>(countLinesPath(countId), config);
    return data;
  },
  /** What was seen, in the places it was seen in: a repeat counts them again. */
  async count(countId: string, lines: CountedLine[]): Promise<void> {
    await apiClient.put(countLinesPath(countId), { lines });
  },
};

/** When a product is ordered again, for each warehouse (D-163). */
export const reorderRulesApi = resourceApi<
  ReorderRuleRead,
  ReorderRuleRead,
  Schema<'ReorderRuleCreate'>,
  Schema<'ReorderRuleUpdate'>
>('/reorder-rules');
/** Those of them to order now: only a list. */
export const dueRulesApi = resourceApi<ReorderRuleRead, ReorderRuleRead, never, never>(
  '/reorder-rules/due',
);

/** Where what was counted is sent, now or once there is a connection (D-165). */
export const countLinesPath = (countId: string) =>
  `/inventory-counts/${encodeURIComponent(countId)}/lines`;
