import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { VariationCreate, VariationRead } from '../api/contractsApi';
import type { VariationValues } from '../schemas/contractSchemas';

/** A variation order's form (Workflow G): its value, its days, and its cost for whoever sees it. */
export const EMPTY_VARIATION: VariationValues = {
  title: '',
  description: '',
  amount: '',
  extension_days: '0',
  cost_estimate: '',
  bill_on: null,
};

export const toVariationValues = (variation: VariationRead): VariationValues => ({
  title: variation.title,
  description: variation.description ?? '',
  amount: plainDecimal(variation.amount),
  extension_days: String(variation.extension_days),
  cost_estimate: variation.cost_estimate ? plainDecimal(variation.cost_estimate) : '',
  bill_on: variation.bill_on,
});

/** The cost estimate goes only from whoever may see it: the API refuses it from anybody else. */
export function toVariationBody(values: VariationValues, costs: boolean): VariationCreate {
  return {
    title: values.title,
    description: orNull(values.description),
    amount: normalDecimal(values.amount),
    extension_days: toWholeNumber(values.extension_days) ?? 0,
    ...(costs
      ? { cost_estimate: values.cost_estimate.trim() ? normalDecimal(values.cost_estimate) : null }
      : {}),
    bill_on: values.bill_on,
  };
}
