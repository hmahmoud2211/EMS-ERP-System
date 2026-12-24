import { apiClient, resourceApi, type Schema } from '@/api';
import type { ActionHeaders } from '@/hooks/useActionKey';

export type WarehouseRead = Schema<'WarehouseRead'>;
export type WarehouseSummary = Schema<'WarehouseSummary'>;
export type BinRead = Schema<'StorageLocationRead'>;
export type StockPlace = Schema<'StockPlace'>;
export type StockedProduct = Schema<'StockedProduct'>;
export type StockOnHand = Schema<'StockOnHand'>;
export type ProductStock = Schema<'ProductStockRead'>;
export type WarehouseStock = Schema<'WarehouseStock'>;
export type MoveKind = Schema<'MoveKind'>;
export type MoveListItem = Schema<'StockMoveListItem'>;
export type OperationListItem = Schema<'StockOperationListItem'>;
export type OperationRead = Schema<'StockOperationRead'>;
/** What a move cost is left out for whoever may not see it. */
type Costs = 'unit_cost' | 'value' | 'cost_variance';
export type OperationMove = Omit<OperationRead['moves'][number], Costs> &
  Partial<Pick<OperationRead['moves'][number], Costs>>;
export type SerialRead = Schema<'SerialNumberRead'>;
export type SerialStatus = Schema<'SerialStatus'>;

export const warehousesApi = resourceApi<
  WarehouseRead,
  WarehouseRead,
  Schema<'WarehouseCreate'>,
  Schema<'WarehouseUpdate'>
>('/warehouses');

export const binsApi = resourceApi<
  BinRead,
  BinRead,
  Schema<'StorageLocationCreate'>,
  Schema<'StorageLocationUpdate'>
>('/storage-locations');

// What is only read, as it comes about by operations: nothing here is created or changed itself.
export const stockApi = resourceApi<StockOnHand, never, never, never>('/stock');
export const movesApi = resourceApi<MoveListItem, never, never, never>('/stock-moves');
export const serialsApi = resourceApi<SerialRead, SerialRead, never, never>('/serial-numbers');
export const operationsApi = resourceApi<OperationListItem, OperationRead, never, never>(
  '/stock-operations',
);

export async function fetchProductStock(id: string, signal?: AbortSignal): Promise<ProductStock> {
  const url = `/products/${encodeURIComponent(id)}/stock`;
  const { data } = await apiClient.get<ProductStock>(url, { signal });
  return data;
}

export type StockReceipt = Schema<'StockReceiptCreate'>;
export type StockIssue = Schema<'StockIssueCreate'>;
export type StockTransfer = Schema<'StockTransferCreate'>;
export type StockReturn = Schema<'StockReturnCreate'>;

/** What moves stock, with the path that records it (D-162). */
export type StockDocument =
  | { path: '/stock-receipts'; body: StockReceipt }
  | { path: '/stock-issues'; body: StockIssue }
  | { path: '/stock-transfers'; body: StockTransfer }
  | { path: '/stock-returns'; body: StockReturn };

/** Records an operation, whole or not at all. The key makes a repeat move nothing twice. */
export async function recordOperation(
  { path, body }: StockDocument,
  headers: ActionHeaders,
): Promise<OperationRead> {
  const { data } = await apiClient.post<OperationRead>(path, body, { headers });
  return data;
}
