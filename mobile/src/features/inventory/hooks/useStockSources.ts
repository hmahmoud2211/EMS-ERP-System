import { useMemo } from 'react';

import type { RecordOption, RecordSource } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';
import { joinDetails } from '@/localization';
import { subtractDecimals } from '@/utils/decimals';

import type { ProductListItem } from '../api/catalogueApi';
import type { StockOnHand } from '../api/stockApi';
import { products } from './useCatalogueQueries';
import { bins, stock, warehouses } from './useStockQueries';
import { useStockText } from './useStockText';

const ACTIVE = { status: 'active' } as const;
/** A service is never in stock. */
const STOCKED = { ...ACTIVE, kind: ['equipment', 'spare_part', 'consumable'] } as const;

/** An option that keeps the whole record, for a form that needs more of it than its name. */
export interface ItemOption<Item> extends RecordOption {
  item: Item;
}
/** The record behind an option of one of these sources. */
export function itemOf<Item>(option: RecordOption | null): Item | null {
  return option && 'item' in option ? (option as ItemOption<Item>).item : null;
}

/** What can still be taken of something on hand: the rest is kept for somebody. */
export const freeOf = (held: StockOnHand) =>
  subtractDecimals(held.quantity, held.reserved_quantity) ?? held.quantity;

/** Warehouses, bins, products, and what is in stock, to pick from. */
export function useStockSources() {
  const toOption = useRecordOption();
  const text = useStockText();
  return useMemo(() => {
    const productOption = (item: ProductListItem): ItemOption<ProductListItem> => ({
      id: item.id,
      label: text.named(item),
      description: joinDetails([item.number, item.part_number]),
      item,
    });
    const stockOption = (item: StockOnHand): ItemOption<StockOnHand> => ({
      id: item.id,
      label: text.named(item.product),
      description: joinDetails([
        item.location.code,
        text.label(item.lot?.number, item.serial?.number),
        text.quantity(freeOf(item), item.product.unit),
      ]),
      item,
    });
    return {
      warehouses: warehouses.source(toOption, ACTIVE),
      /** The bins of a warehouse. */
      bins: (warehouseId: string | null) =>
        bins.source(toOption, { ...ACTIVE, warehouse_id: warehouseId ?? '' }),
      products: products.source(productOption, STOCKED),
      /** What a warehouse has, of one product if it is known which. */
      onHand: (warehouseId: string | null, productId?: string | null): RecordSource<StockOnHand> =>
        stock.source(stockOption, {
          warehouse_id: warehouseId ?? '',
          ...(productId ? { product_id: productId } : {}),
        }),
    };
  }, [toOption, text]);
}
