import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';

import type { ReorderRuleRead } from '../api/stockControlApi';
import type { ReorderValues } from '../schemas/reorderSchema';

export const EMPTY_RULE: ReorderValues = {
  product_id: null,
  warehouse_id: null,
  minimum_quantity: '',
  reorder_point: '',
  reorder_quantity: '',
};
export const toRuleValues = (rule: ReorderRuleRead): ReorderValues => ({
  product_id: rule.product.id,
  warehouse_id: rule.warehouse.id,
  minimum_quantity: plainDecimal(rule.minimum_quantity),
  reorder_point: plainDecimal(rule.reorder_point),
  reorder_quantity: rule.reorder_quantity ? plainDecimal(rule.reorder_quantity) : '',
});
/** A rule stays its product's, and its warehouse's. */
export const toRuleBody = (values: ReorderValues) => ({
  of: { product_id: values.product_id ?? '', warehouse_id: values.warehouse_id ?? '' },
  changes: {
    minimum_quantity: normalDecimal(values.minimum_quantity),
    reorder_point: normalDecimal(values.reorder_point),
    reorder_quantity:
      values.reorder_quantity.trim() === '' ? null : normalDecimal(values.reorder_quantity),
  },
});
export type RuleBody = ReturnType<typeof toRuleBody>;
