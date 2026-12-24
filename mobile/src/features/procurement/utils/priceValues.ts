import { normalDecimal } from '@/components';
import { isZeroDecimal, plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { SupplierPriceRead } from '../api/suppliersApi';
import type { PriceValues } from '../schemas/supplierSchemas';
import { numberText } from './supplierValues';

export const EMPTY_PRICE: PriceValues = {
  supplier_id: null,
  product_id: null,
  supplier_part_number: '',
  unit_price: '',
  currency_code: '',
  min_quantity: '',
  lead_time_days: '',
  valid_from: null,
  valid_until: null,
};
export const toPriceValues = (price: SupplierPriceRead): PriceValues => ({
  supplier_id: price.supplier.id,
  product_id: price.product.id,
  supplier_part_number: price.supplier_part_number ?? '',
  unit_price: plainDecimal(price.unit_price.amount),
  currency_code: price.unit_price.currency,
  min_quantity: isZeroDecimal(price.min_quantity) ? '' : plainDecimal(price.min_quantity),
  lead_time_days: numberText(price.lead_time_days),
  valid_from: price.valid_from,
  valid_until: price.valid_until,
});
/** A price stays its supplier's, its product's, and in its currency. */
export const toPriceBody = (values: PriceValues) => ({
  changes: {
    supplier_part_number: orNull(values.supplier_part_number),
    unit_price: normalDecimal(values.unit_price),
    min_quantity: values.min_quantity.trim() === '' ? '0' : normalDecimal(values.min_quantity),
    lead_time_days: toWholeNumber(values.lead_time_days),
    valid_from: values.valid_from ?? '',
    valid_until: values.valid_until,
  },
  of: {
    supplier_id: values.supplier_id ?? '',
    product_id: values.product_id ?? '',
    currency_code: values.currency_code,
  },
});
export type PriceBody = ReturnType<typeof toPriceBody>;
