import type { TFunction } from 'i18next';
import { z } from 'zod';

import { requiredChoice, requireOrder } from '@/validation/choices';
import { optionalText } from '@/validation/fields';

import { MAX_NOTE } from '../constants/procurement';
import { daysField, priceField } from './supplierSchemas';

/** `SupplierQuotationCreate` and `SupplierQuotationUpdate`. Prices and notes are by the line of the
 * request for quotation; one that is empty, or was never
 * touched, is a line that wasn't quoted. */
export function createQuotationSchema(t: TFunction) {
  return z
    .object({
      reference: optionalText(t, 100),
      received_on: requiredChoice(t),
      valid_until: z.string().nullable(),
      currency_code: z.string().min(1, t('validation.choose')),
      delivery_cost: priceField(t, { required: false }),
      lead_time_days: daysField(t),
      payment_terms_days: daysField(t),
      notes: optionalText(t, 4000),
      prices: z.record(z.string(), priceField(t, { required: false }).optional()),
      line_notes: z.record(z.string(), optionalText(t, MAX_NOTE).optional()),
    })
    .superRefine(requireOrder(t, 'received_on', ['valid_until']))
    .superRefine(({ prices }, context) => {
      if (Object.values(prices).some((price) => price?.trim())) return;
      const message = t('procurement.quotations.noPrice');
      context.addIssue({ code: 'custom', path: ['prices'], message });
    });
}
export type QuotationValues = z.infer<ReturnType<typeof createQuotationSchema>>;
